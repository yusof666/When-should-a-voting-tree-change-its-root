"""Once per tree direction. All topology choices and transmission priorities
are independent of the votes. Idle opportunities are public and cost time.
"""
from dataclasses import dataclass
from functools import lru_cache
from math import comb

from experiments.decision_code import Code


def width(alphabet):
    if alphabet<1:
        raise ValueError(alphabet)
    return (alphabet-1).bit_length()


def hist_size(s,k):
    return comb(s+k-1,k-1)


def rank_hist(h):
    # Positions of the separators in stars and bars, in colex order.
    pos = -1
    result = 0
    for j,hj in enumerate(h[:-1],1):
        pos += hj+1
        result += comb(pos,j)
    return result


def unrank_hist(s,k,r):
    if not 0<=r<hist_size(s,k):
        raise ValueError("bad composition")
    top = s+k-1
    res = []
    for j in range(k-1,0,-1):
        a,b = j-1,top
        while a+1<b:
            mid = (a+b)//2
            if comb(mid,j)<=r:
                a = mid
            else:
                b = mid
        r -= comb(a,j)
        res.append(top-1-a)
        top = a
    return (top,)+tuple(reversed(res))


@dataclass(frozen=True)
class Plan:
    root: int
    cut: int
    parent: tuple
    children: tuple
    size: tuple
    depth: tuple
    height: tuple

    @property
    def radius(self):
        return max(self.depth)


def trees(g):
    for cut in range(g.c):
        edge = {cut,(cut+1)%g.c}
        neighbors = [[v for v in g.neighbors(i) if {i,v}!=edge] for i in range(g.n)]
        for root in range(g.n):
            order = [root]
            parent = [-1]*g.n
            children = [[] for i in parent]
            size,depth,height = [1]*g.n,[0]*g.n,[0]*g.n
            for i in order:
                for k in neighbors[i]:
                    if k==parent[i]:
                        continue
                    parent[k],depth[k] = i,1+depth[i]
                    children[i].append(k)
                    order.append(k)
            for i in reversed(order[1:]):
                size[parent[i]] += size[i]
                height[parent[i]] = max(height[parent[i]],height[i]+1)
            if len(order)!=g.n or size[root]!=g.n:
                raise ArithmeticError("not a spanning tree")
            yield Plan(root,cut,tuple(parent),tuple(map(tuple,children)),tuple(size),
                       tuple(depth),tuple(height))


MODES = ("full","sufficient","conditional","opt")


@lru_cache(maxsize=128)
def widths(n,k,t,mode):
    if mode not in MODES:
        raise ValueError(mode)
    code = Code(n,k,t)
    action_count = k+int(k*(t-1)>=n)
    result = [(0,0)]
    for s in range(1,n):
        a,b = code.sizes(s)
        result.append((width(a if mode in ("sufficient","opt") else hist_size(s,k)),
                       width(b if mode in ("conditional","opt") else action_count)))
    return tuple(result)


def costs(plan,tab):
    pairs = [tab[s] for i,s in enumerate(plan.size) if i!=plan.root]
    return sum(u+d for u,d in pairs),sum((u+7)//8+(d+7)//8 for u,d in pairs)


def optimize(g,k,t):
    tables = {m:widths(g.n,k,t,m) for m in MODES}
    best = {}
    for plan in trees(g):
        R,L = plan.radius,sum(plan.depth)
        for mode,v in tables.items():
            b,y = costs(plan,v)
            for criterion,key in (("center",(R,b,L)),("wire",(b,R,L)),("bytes",(R,y,b,L))):
                dest = mode,criterion
                if dest not in best or key<best[dest][0]:
                    best[dest] = key,plan
    return {k:p for k,(_,p) in best.items()}


def one(j,k):
    return tuple(int(j==a) for a in range(k))


def add(h,y):
    return tuple(a+b for a,b in zip(h,y))


@lru_cache(maxsize=128)
def homogeneous(n,k,t,s,compressed):
    code = Code(n,k,t)
    encode = code.encode if compressed else rank_hist
    return tuple(encode(tuple(s if i==j else 0 for j in range(k))) for i in range(k))


def prefix_test(sym,base,short,k):
    """Independent code, for secondary variable-length accounting only."""
    if base<=width(k)+1:
        return base
    if sym in short:
        bits = "0"+format(short.index(sym),f"0{width(k)}b")
    else:
        bits = "1"+format(sym,f"0{base}b")
    received = int(bits[1:],2)
    decoded = short[received] if bits[0]=="0" else received
    if decoded!=sym:
        raise ArithmeticError("prefix mismatch")
    return len(bits)


def run(votes,table,plan,k,t,mode):
    """Ranks only on links. No sibling values, controller or early global break."""
    n = len(votes)
    code = Code(n,k,t)
    tab = widths(n,k,t,mode)
    compressed = mode in ("sufficient","opt")
    contextual = mode in ("conditional","opt")
    options_all = tuple(range(-1 if k*(t-1)>=n else 0,k))
    par,child,sizes = plan.parent,plan.children,plan.size
    partial = [one(v,k) for v in votes]
    if any(sum(h)!=1 for h in partial):
        raise ValueError("invalid votes")
    missing = list(map(len,child))
    # Reply dictionaries are constructed independently at both endpoints.
    incoming,own = [{} for _ in votes],[None]*n
    sent = [False]*n
    result = [None]*n
    times = [2*n*len(table)+1]*n
    bits = aligned = messages = tick = variable = 0
    link = []
    for order,rank in table:
        pending = [q[:] for q in rank]
        for i in order:
            tick += 1
            pool = pending[i]
            if not missing[i] and i!=plan.root and not sent[i] and par[i] in pool:
                j = par[i]
                s = sizes[i]
                state = code.encode(partial[i])
                own[i] = code.options(s,state) if contextual else options_all
                rank_sent = state if compressed else rank_hist(partial[i])
                cost = tab[s][0]
                if not 0<=rank_sent<1<<cost:
                    raise ArithmeticError("upward overflow")
                variable += prefix_test(rank_sent,cost,homogeneous(n,k,t,s,compressed),k)
                # At parent, public sizes and rank are the only inputs.
                payload = code.decode(s,rank_sent) if compressed else unrank_hist(s,k,rank_sent)
                other = rank_sent if compressed else code.encode(payload)
                incoming[j][i] = code.options(s,other) if contextual else options_all
                partial[j] = add(partial[j],payload)
                missing[j] -= 1
                sent[i] = True
                if j==plan.root and not missing[j]:
                    result[j],times[j] = code.decide(partial[j]),tick
            elif result[i] is not None and any(v in incoming[i] for v in pool):
                j = max((v for v in pool if v in incoming[i]),key=plan.height.__getitem__)
                rank_sent = incoming[i].pop(j).index(result[i])
                cost = tab[sizes[j]][1]
                if not 0<=rank_sent<1<<cost or result[j] is not None:
                    raise ArithmeticError("invalid return")
                variable += max(1,width(len(own[j])))
                result[j],times[j] = own[j][rank_sent],tick
            else:
                # Leave an unready parent link and deep branches for later.
                j = min(pool,key=lambda v:(v==par[i], plan.height[v] if par[v]==i else -1))
                pool.remove(j)
                continue
            pool.remove(j)
            bits += cost
            aligned += (cost+7)//8
            messages += 1
            link.append((tick,i,j,cost,rank_sent))
        if any(pending):
            raise ArithmeticError("incomplete sweep")
        # All locally available sends have finished after 2n-2 messages.
        if messages==2*n-2:
            break
    true = code.decide(tuple(votes.count(j) for j in range(k)))
    if any(v is not None and v!=true for v in result):
        raise ArithmeticError("decision error")
    if len(table)>=2*plan.radius and (None in result or max(times)>2*n*2*plan.radius):
        raise ArithmeticError("service bound")
    if messages==2*n-2 and costs(plan,tab)!=(bits,aligned):
        raise ArithmeticError("bit mismatch")
    return dict(decision=true,nodes=times,bits=bits,aligned=aligned,messages=messages,variable=variable,
                transcript=link,root=plan.root,cut=plan.cut,radius=plan.radius)
