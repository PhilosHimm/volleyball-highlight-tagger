"""Turn VolleyVision's action model (YOLOv8m, github.com/shukkkur/VolleyVision, AGPL-3.0 or CC BY-NC-ND 4.0: see README.md) into OpenVINO.
Only the numbers are read from the .pt file; nothing stored in it is run. Usage: vv_convert.py model.pt out.xml"""
import sys;sys.modules['openvino_telemetry']=None   # OpenVINO works without it, and nothing is reported to Intel or Google
import zipfile,pickle,numpy as np,openvino as ov
import openvino.opset13 as op
z=zipfile.ZipFile(sys.argv[1]);root=z.namelist()[0].split('/')[0]
T={'FloatStorage':'f4','HalfStorage':'f2','LongStorage':'i8','IntStorage':'i4','BoolStorage':'?','DoubleStorage':'f8'}
class Stub:
    def __init__(s,*a,**k):pass
    def __setstate__(s,d):s.__dict__.update(d if isinstance(d,dict) else {'state':d})
def tensor(st,off,size,stride,*a):return np.lib.stride_tricks.as_strided(st[off:],size,[x*st.itemsize for x in stride]).copy() if size else st[off]
class U(pickle.Unpickler):
    def find_class(s,m,n):
        if n.endswith('Storage'):return T[n]
        if n=='_rebuild_tensor_v2':return tensor
        if n=='_rebuild_parameter':return lambda d,*a:d
        if (m,n)==('collections','OrderedDict'):return dict
        return type(n,(Stub,),{})
    def persistent_load(s,p):return np.frombuffer(z.read(f'{root}/data/{p[2]}'),p[1])
M=U(z.open(f'{root}/data.pkl')).load()['model'];L=M._modules['model']._modules
sub=lambda m,k:m._modules[k]
def conv2d(x,m):
    w=m._parameters['weight'].astype('f4');b=m._parameters.get('bias');k=w.shape[-1];s=m.stride[0];p=m.padding[0]
    y=op.convolution(x,op.constant(w),[s,s],[p,p],[p,p],[1,1]);return op.add(y,op.constant(b.astype('f4').reshape(1,-1,1,1))) if b is not None else y
def conv(x,m):
    if 'bn' in m._modules:                              # fold the normalising step into the filter
        c,n=sub(m,'conv'),sub(m,'bn');q=n._parameters['weight'].astype('f4')/np.sqrt(n._buffers['running_var'].astype('f4')+n.eps)
        b=n._parameters['bias'].astype('f4')-n._buffers['running_mean'].astype('f4')*q
        if c._parameters.get('bias') is not None:b=b+c._parameters['bias'].astype('f4')*q
        w=c._parameters['weight'].astype('f4')*q[:,None,None,None];s,p=c.stride[0],c.padding[0]
        x=op.add(op.convolution(x,op.constant(w),[s,s],[p,p],[p,p],[1,1]),op.constant(b.reshape(1,-1,1,1)))
    else:x=conv2d(x,sub(m,'conv'))
    return op.swish(x)
def c2f(x,m):
    a,b=op.split(conv(x,sub(m,'cv1')),1,2).outputs();Y=[a,b]
    for t in sub(m,'m')._modules.values():
        y=conv(conv(Y[-1],sub(t,'cv1')),sub(t,'cv2'));Y.append(op.add(Y[-1],y) if t.add else y)
    return conv(op.concat(Y,1),sub(m,'cv2'))
def sppf(x,m):
    Y=[conv(x,sub(m,'cv1'))];k=sub(m,'m').kernel_size;k=k if isinstance(k,int) else k[0]
    for _ in range(3):Y.append(op.max_pool(Y[-1],[1,1],[1,1],[k//2]*2,[k//2]*2,[k,k]).output(0))
    return conv(op.concat(Y,1),sub(m,'cv2'))
def up(x):return op.interpolate(x,op.constant(np.array([2.,2.],'f4')),'nearest','scales',coordinate_transformation_mode='asymmetric',nearest_mode='floor',axes=op.constant(np.array([2,3])))
N=int(sys.argv[3]) if len(sys.argv)>3 else 640
inp=op.parameter([-1,3,N,N],np.float32,name='image');O=[]
for k,m in L.items():
    k=int(k);t=type(m).__name__;f=m.f;x=(O[-1] if O else inp) if f==-1 else [O[-1] if i==-1 else O[i] for i in f]
    if t=='Conv':O.append(conv(x,m))
    elif t=='C2f':O.append(c2f(x,m))
    elif t=='SPPF':O.append(sppf(x,m))
    elif t=='Upsample':O.append(up(x))
    elif t=='Concat':O.append(op.concat(x,1))
    elif t=='Detect':
        B,C=[],[]
        for i,x_ in enumerate(x):
            for key,out,ch in(('cv2',B,64),('cv3',C,5)):
                q=sub(sub(m,key),str(i));y=conv2d(conv(conv(x_,sub(q,'0')),sub(q,'1')),sub(q,'2'));out.append(op.reshape(y,[0,ch,-1],True))
        b,c=op.concat(B,2),op.sigmoid(op.concat(C,2))
        p=op.softmax(op.reshape(b,[0,4,16,-1],True),2);d=op.reduce_sum(op.multiply(p,op.constant(np.arange(16,dtype='f4').reshape(1,1,16,1))),op.constant(np.array([2])),False)
        G=[];Q=[]
        for s in(8,16,32):
            n=N//s;gy,gx=np.mgrid[:n,:n]+.5;G.append(np.stack([gx.ravel(),gy.ravel()]));Q.append(np.full(n*n,s))
        g=op.constant(np.concatenate(G,1)[None].astype('f4'));q=op.constant(np.concatenate(Q)[None,None].astype('f4'))
        lt,rb=op.split(d,1,2).outputs();out=op.concat([op.multiply(op.subtract(g,lt),q),op.multiply(op.add(g,rb),q),c],1)
r=op.result(out);ov.save_model(ov.Model([r],[inp],'volleyvision_actions'),sys.argv[2]);print('saved',M.names)
