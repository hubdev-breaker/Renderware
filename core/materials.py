"""Read a bounded subset of Blender Principled surfaces. No scene names or slots."""

def surface_detail(values):
    import math
    if not isinstance(values,(tuple,list)) or len(values)!=4 or any(
        type(v) not in (int,float) or not math.isfinite(v) or not 0<=v<=limit
        for v,limit in zip(values,(1000,2,1,1))
    ):
        raise ValueError('Invalid surface detail')
    return values

def source(socket):
    return socket.links[0].from_node if socket.is_linked else None

def tile(node,register):
    if node.type!='TEX_IMAGE' or not node.image:
        raise ValueError('Expected an image texture')
    return register(node.image)

def principled(mat,register):
    nodes=mat.node_tree.nodes
    output=next(n for n in nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output)
    bs=source(output.inputs['Surface'])
    if not bs or bs.type!='BSDF_PRINCIPLED':
        raise ValueError('A Principled BSDF must feed Surface directly')
    inputs=bs.inputs
    def scalar(k):
        if inputs[k].is_linked:raise ValueError('Unsupported linked parameter '+k)
        return float(inputs[k].default_value)
    def rgb(k):return list(inputs[k].default_value)[:3]
    m=dict(ior=scalar('IOR'),coat=scalar('Coat Weight'),coatRough=scalar('Coat Roughness'),
           coatIOR=scalar('Coat IOR'),anisotropy=scalar('Anisotropic'),rotation=scalar('Anisotropic Rotation'),
           transmission=scalar('Transmission Weight'),subsurface=scalar('Subsurface Weight'),
           radius=[r*scalar('Subsurface Scale') for r in rgb('Subsurface Radius')],
           absorption=[0.,0.,0.])
    volume=source(output.inputs['Volume'])
    if volume:
        if volume.type!='VOLUME_ABSORPTION' or any(s.is_linked for s in volume.inputs):
            raise ValueError('Only constant Volume Absorption is supported')
        m['absorption']=[(1-v)*volume.inputs['Density'].default_value for v in volume.inputs['Color'].default_value[:3]]
    color=source(inputs['Base Color'])
    if not color:
        m.update(color=rgb('Base Color'),rough=scalar('Roughness'),metal=scalar('Metallic'))
    elif color.type=='TEX_IMAGE':
        rough=source(inputs['Roughness']);metal=source(inputs['Metallic']);normal=source(inputs['Normal'])
        if not rough and not metal:
            m.update(color=[1,1,1],rough=scalar('Roughness'),metal=scalar('Metallic'),
                     tile=tile(color,register),srgb=color.image.colorspace_settings.name=='sRGB')
            if normal:
                if normal.type!='BUMP' or source(normal.inputs['Height'])!=color:raise ValueError('Expected bump from same texture')
                m['height']=normal.inputs['Strength'].default_value*normal.inputs['Distance'].default_value
            return m
        if not rough or rough!=metal or rough.type!='SEPARATE_COLOR' or not normal or normal.type!='NORMAL_MAP':
            raise ValueError('Expected packed roughness/metallic and tangent normal')
        if [inputs[k].links[0].from_socket.name for k in ('Roughness','Metallic')]!=['Green','Blue']:
            raise ValueError('Expected G roughness, B metallic')
        m.update(tile=tile(color,register),srgb=color.image.colorspace_settings.name=='sRGB',
                 rmTile=tile(source(rough.inputs[0]),register),normalTile=tile(source(normal.inputs['Color']),register),rough=.5)
    else:raise ValueError('Unsupported base colour graph')
    return m
