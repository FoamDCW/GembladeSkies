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
# Gemblade Skies: Skybound Adventure. Original 16-bar, 120 BPM, D-major fantasy cue.
# 32-second circular arrangement; independent SFX below remain byte-for-byte unchanged.
import random
rng=random.Random(372038)
BPM=120
BEAT=60/BPM
BAR=4*BEAT
N=RATE*32
mix=[0.0]*N
# Bright heroic progression, contrasting minor-colour middle section, dominant return.
chords=[
 (50,57,62,66,69),(47,54,59,62,66),(43,50,55,59,62),(45,52,57,61,64),
 (50,57,62,66,69),(54,57,62,66,69),(43,50,55,59,62),(45,52,57,61,64),
 (47,54,59,62,66),(43,50,55,59,62),(50,57,62,66,69),(45,52,57,61,64),
 (43,50,55,59,62),(45,52,57,61,64),(50,57,62,66,69),(45,52,57,61,64)]
# (beat offset, MIDI pitch, duration in beats), sixteen original phrases.
melodies=[
 [(0,74,.75),(.75,78,.25),(1,81,1),(2,79,.5),(2.5,78,.5),(3,76,1)],
 [(0,78,.5),(.5,76,.5),(1,74,1),(2,71,.75),(3,74,.5),(3.5,76,.5)],
 [(0,79,1),(1,78,.5),(1.5,76,.5),(2,74,1),(3,71,1)],
 [(0,73,.5),(.5,76,.5),(1,81,1),(2,83,.5),(2.5,81,.5),(3,76,1)],
 [(0,74,.5),(.5,76,.5),(1,78,.5),(1.5,81,.5),(2,86,1.5)],
 [(0,85,.5),(.5,81,.5),(1,78,1),(2,76,.5),(2.5,78,.5),(3,81,1)],
 [(0,83,1),(1,81,.5),(1.5,79,.5),(2,74,1),(3,79,1)],
 [(0,76,.75),(.75,73,.25),(1,76,1),(2,81,1.5)],
 [(0,78,1),(1,81,.5),(1.5,83,.5),(2,86,1),(3,83,1)],
 [(0,79,.5),(.5,83,.5),(1,86,1),(2,83,.5),(2.5,81,.5),(3,79,1)],
 [(0,78,.5),(.5,76,.5),(1,74,1),(2,78,.5),(2.5,81,.5),(3,86,1)],
 [(0,85,1),(1,83,.5),(1.5,81,.5),(2,76,1.5)],
 [(0,79,.5),(.5,81,.5),(1,83,1),(2,86,1),(3,83,.5),(3.5,79,.5)],
 [(0,81,1),(1,85,.5),(1.5,88,.5),(2,85,1),(3,81,1)],
 [(0,86,1.5),(1.5,81,.5),(2,78,.5),(2.5,76,.5),(3,74,1)],
 [(0,76,.5),(.5,73,.5),(1,69,1),(2,73,.5),(2.5,76,.5),(3,81,.75)]]
def note(start,m,d,amp,kind):
    f=hz(m);length=int(d*RATE);offset=round(start*RATE)
    for i in range(length):
        t=i/RATE
        p=TAU*f*t
        if kind=='strings':
            env=min(1,t/.09,max(0,(d-t)/.15))
            v=.65*math.sin(p)+.23*math.sin(p*2.002)+.11*math.sin(p*3)+.12*math.sin(p*.997)
        elif kind=='horn':
            env=min(1,t/.055,max(0,(d-t)/.095))
            q=p+.15*math.sin(TAU*5*t)*min(1,t/.2)
            v=.74*math.sin(q)+.22*math.sin(2*q)+.1*math.sin(3*q)
        elif kind=='flute':
            env=min(1,t/.035,max(0,(d-t)/.075))
            q=p+.11*math.sin(TAU*5.4*t)
            v=.85*math.sin(q)+.12*math.sin(2*q)+.06*math.sin(3*q)
        elif kind=='bass':
            env=min(1,t/.012,max(0,(d-t)/.05))*math.exp(-t*1.5)
            v=.84*math.sin(p)+.18*math.sin(2*p)
        else:
            env=min(1,t/.008)*math.exp(-t*5.7)*min(1,max(0,(d-t)/.055))
            v=math.sin(p)+.35*math.sin(p*2.003)+.18*math.sin(p*3.006)*math.exp(-t*6)
        mix[(offset+i)%N]+=v*env*amp

def drum(start,kind,amp):
    d={'kick':.22,'snare':.16,'hat':.065,'cymbal':.58}[kind]
    offset=round(start*RATE)
    last=0
    for i in range(int(d*RATE)):
        t=i/RATE
        noise=rng.uniform(-1,1)
        high=noise-last;last=noise
        if kind=='kick':
            v=math.sin(TAU*(53*t+6*(1-math.exp(-t*24))))*math.exp(-t*18)
        elif kind=='snare':
            v=(.42*noise+.35*math.sin(TAU*176*t))*math.exp(-t*29)
        elif kind=='hat':
            v=high*.44*math.exp(-t*73)
        else:
            v=high*.35*math.exp(-t*8)
        env=min(1,t/.003,max(0,(d-t)/.012))
        mix[(offset+i)%N]+=v*env*amp

for bar,chord in enumerate(chords):
    start=bar*BAR
    lift=1.12 if bar>=12 else 1.0
    # Bowed harmony with short rhythmic pulses and an active harp ostinato.
    for m in chord[1:]:
        note(start-.04,m,BAR+.09,.023*lift,'strings')
    arp=[1,2,3,4,2,3,4,3]
    for k,degree in enumerate(arp):
        note(start+k*BEAT/2,chord[degree]+12,.31,.031*lift,'harp')
    for beat in (0,1.5,2,3):
        note(start+beat*BEAT,chord[0] if beat!=3 else chord[1]-12,.22,.085,'bass')
    for beat,pitch,duration in melodies[bar]:
        note(start+beat*BEAT,pitch,max(.12,duration*BEAT-.018),.105*lift,'flute')
        if bar in (0,3,4,7,12,13,14,15) and duration>=.75:
            note(start+beat*BEAT,pitch-12,max(.16,duration*BEAT),.051,'horn')
    for beat in (0,2):drum(start+beat*BEAT,'kick',.16)
    for beat in (1,3):drum(start+beat*BEAT,'snare',.105)
    for k in range(8):drum(start+k*BEAT/2,'hat',.043 if k%2 else .065)
    if bar in (0,4,8,12):drum(start,'cymbal',.095)
    if bar in (3,7,11,15):
        for beat in (3.25,3.5,3.75):drum(start+beat*BEAT,'snare',.07)
# Circular early reflections: all notes and tails wrap across the seam.
dry=mix[:]
for i in range(N):
    mix[i]+=.105*dry[(i-round(.125*RATE))%N]+.065*dry[(i-round(.25*RATE))%N]
# Remove DC and verify signal level, duration, seam, and no silent section.
dc=sum(mix)/N
for i in range(N):mix[i]-=dc
peak=max(abs(x) for x in mix)
assert peak>0
gain=.76/peak
rms=math.sqrt(sum((x*gain)**2 for x in mix)/N)
assert .025<rms<.40, rms
seam=abs(mix[0]-mix[-1])*gain
max_step=max(abs(mix[i]-mix[i-1])*gain for i in range(1,N))
assert seam<=max_step+1e-9, 'Loop seam exceeds internal sample transitions'
assert all(max(abs(x) for x in mix[k:k+RATE])*gain>.035 for k in range(0,N,RATE))
save('title_bgm.wav',mix)
print('SKYBOUND_ADVENTURE PASS: 120 BPM, 16 bars, 32s, RMS %.3f, seam %.5f'%(rms,seam))
save('tap.wav',[math.sin(TAU*(760*t-580*t*t))*math.exp(-34*t)*min(1,t/.003)*min(1,(.16-t)/.01) for t in (i/RATE for i in range(int(.16*RATE)))])
save('crystal.wav',[(math.sin(TAU*1046.5*t)+.53*math.sin(TAU*1568*t)+.28*math.sin(TAU*2093*t))*math.exp(-7*t)*min(1,t/.009)*min(1,(.7-t)/.04) for t in (i/RATE for i in range(int(.7*RATE)))])
