"""Every whistle-like sound in a game: [start, length, pitch Hz, loudness dB over background, left-right dB]."""
import sys,json,subprocess,numpy as np
from pathlib import Path
from scipy.signal import stft
from scipy.ndimage import median_filter,label
B=Path(__file__).resolve().parents[2]/'sessions';SR=16000;H=256
def sound(video):
    p=subprocess.run(['ffmpeg','-v','error','-i',str(video),'-vn','-ac','2','-ar',str(SR),'-f','s16le','-'],capture_output=True,check=True).stdout
    return np.frombuffer(p,'<i2').reshape(-1,2).astype('f4')/32768
def whistles(x):
    out=[];n=SR*60
    for a in range(0,len(x),n):                      # a minute at a time, 2 s overlap
        y=x[max(0,a-SR):a+n+SR];t0=max(0,a-SR)/SR
        if len(y)<2048:break
        f,t,L=stft(y[:,0],SR,nperseg=1024,noverlap=1024-H);_,_,R=stft(y[:,1],SR,nperseg=1024,noverlap=1024-H)
        P=(abs(L)**2+abs(R)**2)/2;k=(f>=2200)&(f<=4800);Q=P[k];F=f[k]
        db=10*np.log10(Q+1e-12);noise=np.median(db,0)                                  # a clap or shout lifts the whole band, a whistle does not
        top=db.max(0);slow=median_filter(noise,size=61)
        w=np.sort(Q,0)[-12:].sum(0)/Q.sum(0)                                           # share of the band's power in a few pitches
        on=(top-noise>14)&(top-slow>17)&(w>.72)
        lab,m=label(np.convolve(on,[1]*5,'same')>1)
        for i in range(1,m+1):
            j=np.where((lab==i)&on)[0]
            if len(j)<7:continue
            s,e=t0+t[j[0]],t0+t[j[-1]]
            if not a/SR<=s<a/SR+60:continue
            q=Q[:,j].mean(1);c=float((F*q**2).sum()/(q**2).sum());b=abs(F-c)<500
            l=(abs(L[k][b][:,j])**2).mean();r=(abs(R[k][b][:,j])**2).mean()
            out.append([round(float(s),2),round(float(e-s),2),round(c),round(float((top-slow)[j].max()),1),round(float(10*np.log10((l+1e-12)/(r+1e-12))),1)])
    return out
if __name__=='__main__':
    for g in sys.argv[2:]:
        W=whistles(sound(B/g/'proxy.mp4'));json.dump(W,open(f'{sys.argv[1]}/w{g.split()[1]}.json','w'));print(g,len(W),flush=True)
