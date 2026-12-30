def surface_detail(values):
    import math
    if not isinstance(values,(tuple,list)) or len(values)!=4 or any(
        type(v) not in (int,float) or not math.isfinite(v) or not 0<=v<=limit
        for v,limit in zip(values,(1000,2,1,1))
    ):
        raise ValueError('Invalid surface detail')
    return values
