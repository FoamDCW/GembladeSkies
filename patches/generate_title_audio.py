"""Original deterministic title soundtrack and crystal/tap synthesis. No external media."""
from pathlib import Path
import math, wave, array, sys
RATE=22050
OUT=Path(sys.argv[1]);OUT.mkdir(parents=True,exist_ok=True)
TAU=2*math.pi
def hz(m):return 440*2**((m-69)/12)
def save(name,signal):
    peak=max(abs(x) for x in signal);assert peak>0
    a=array.array('h',(int(max(-1,min(1,x/peak*.76))*32767) for x in signal))
    if sys.byteorder!='little':a.byteswap()
    with wave.open(str(OUT/name),'wb') as w:w.setnchannels(1);w.setsampwidth(2);w.setframerate(RATE);w.writeframes(a.tobytes())
    print(name,len(a)/RATE,'seconds')
# A 32-second, 8-bar original loop at 60 BPM, D-major/Lydian colours.
N=RATE*32
mix=[0.0]*N
chords=[(50,57,62,66,69),(47,54,59,62,66),(43,50,55,59,62),(45,52,57,61,64),(50,57,62,66,68),(47,54,59,62,66),(43,50,55,59,66),(45,52,57,61,64)]
melody=[(0,74),(1.5,76),(2.5,78),(4,81),(6,78),(8,79),(9.5,78),(11,74),(12,73),(14,76),(16,81),(17.5,80),(19,78),(20,76),(22,74),(24,71),(25.5,74),(27,78),(28,76),(30,73)]
def note(start,m,d,amp,kind):
    f=hz(m);length=int(d*RATE);offset=int(start*RATE)
    for i in range(length):
        t=i/RATE
        if kind=='pad':
            env=min(1,t/.65,max(0,(d-t)/.8))
            v=(math.sin(TAU*f*t)+.28*math.sin(TAU*f*2*t)+.15*math.sin(TAU*f*1.003*t))*.65
        else:
            env=min(1,t/.014)*math.exp(-t*(2.1 if kind=='harp' else 1.65))*min(1,max(0,(d-t)/.18))
            v=math.sin(TAU*f*t)+.32*math.sin(TAU*f*2.002*t)+.17*math.sin(TAU*f*3.01*t)*math.exp(-t*5)
        mix[(offset+i)%N]+=v*env*amp
for bar,chord in enumerate(chords):
    for m in chord:note(bar*4-.15,m,4.6,.031,'pad')
    for k in range(8):note(bar*4+k*.5,chord[(k if k<5 else 8-k)%5]+12,1.65,.042,'harp')
for start,m in melody:note(start,m,2.4,.083,'bell')
# Circular room echo preserves the loop boundary.
dry=mix[:]
for i in range(N):mix[i]+=.17*dry[(i-int(.19*RATE))%N]+.09*dry[(i-int(.37*RATE))%N]
save('title_bgm.wav',mix)
save('tap.wav',[math.sin(TAU*(760*t-580*t*t))*math.exp(-34*t)*min(1,t/.003)*min(1,(.16-t)/.01) for t in (i/RATE for i in range(int(.16*RATE)))])
save('crystal.wav',[(math.sin(TAU*1046.5*t)+.53*math.sin(TAU*1568*t)+.28*math.sin(TAU*2093*t))*math.exp(-7*t)*min(1,t/.009)*min(1,(.7-t)/.04) for t in (i/RATE for i in range(int(.7*RATE)))])
