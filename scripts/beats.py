"""Beat / onset / drop map for a music file -> JSON + readable timeline.
usage: python3 beats.py <audio> <out.json>"""
import sys, json, numpy as np, librosa
y, sr = librosa.load(sys.argv[1], sr=22050, mono=True)
dur = len(y)/sr
tempo, beats = librosa.beat.beat_track(y=y, sr=sr, units='time', tightness=100)
tempo = float(np.atleast_1d(tempo)[0])
onset_env = librosa.onset.onset_strength(y=y, sr=sr)
onsets = librosa.onset.onset_detect(onset_envelope=onset_env, sr=sr, units='time', backtrack=False)
times = librosa.times_like(onset_env, sr=sr)
strength = {round(float(t),3): float(onset_env[np.argmin(abs(times-t))]) for t in onsets}
mx = max(strength.values()) if strength else 1
# low-end hits (kick/808) and energy curve
S = np.abs(librosa.stft(y, n_fft=2048, hop_length=512)); freqs = librosa.fft_frequencies(sr=sr, n_fft=2048)
low = S[freqs < 150].sum(0); low = low/low.max(); rms = librosa.feature.rms(S=S)[0]; rms = rms/rms.max()
t2 = librosa.frames_to_time(np.arange(len(low)), sr=sr, hop_length=512)
kicks=[]
for i in range(2,len(low)-1):
    if low[i]>0.45 and low[i]>=low[i-1] and low[i]>=low[i+1] and low[i]-low[max(0,i-4):i].min()>0.25:
        if not kicks or t2[i]-kicks[-1]>0.15: kicks.append(round(float(t2[i]),3))
# drop = biggest energy jump over 0.5s window
w=int(0.5*sr/512); jumps=[(rms[i:i+w].mean()-rms[max(0,i-w):i].mean(), t2[i]) for i in range(w,len(rms)-w)]
drop = round(float(max(jumps)[1]),3) if jumps else None
res={'file':sys.argv[1],'duration':round(dur,3),'tempo_bpm':round(tempo,1),'beat_interval':round(60/tempo,3),
 'beats':[round(float(b),3) for b in beats],'onsets':[{'t':t,'strength':round(s/mx,2)} for t,s in strength.items()],
 'kicks':kicks,'drop':drop,
 'energy_per_quarter_sec':[round(float(rms[(t2>=a)&(t2<a+0.25)].mean()),2) for a in np.arange(0,dur,0.25)]}
json.dump(res,open(sys.argv[2],'w'),indent=1)
print(f"duration {dur:.2f}s  tempo {tempo:.1f} BPM  beat every {60/tempo:.3f}s  drop≈{drop}s")
print('beats :', res['beats']); print('kicks :', kicks)
print('strong onsets (>0.5):', [o['t'] for o in res['onsets'] if o['strength']>0.5])
for i,e in enumerate(res['energy_per_quarter_sec']): print(f"{i*0.25:5.2f}s {'#'*int(e*40)}")
