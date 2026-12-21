#!/usr/bin/env python3
"""Four gentle shots. FFmpeg MCI is the local optical-flow fallback for RIFE."""
import argparse
import math
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
FPS = 30
FLOW_FPS = 120

def smooth(t):
    t = max(0.0, min(1.0, t))
    return t*t*(3-2*t)

def curve(shot, t):
    if shot == 0: return .5
    if shot == 1: return .6 + 1.0*smooth((t-(3.53-2.24))/(3.95-3.53))
    if shot == 2: return 1.5 - 1.1*smooth(t/(4.79-3.95))
    return .4

def source_indices(shot, count):
    # Integrate smooth velocity at 4 substeps per output frame; no repeated
    # selected flow-frame index (motion interpolation itself may have artefacts).
    distance = 0.0
    indices = []
    for i in range(count):
        k = round(distance*FLOW_FPS)
        if indices and k <= indices[-1]:
            raise RuntimeError('Requested speed would duplicate an interpolated frame')
        indices.append(k)
        for q in range(4):
            distance += curve(shot,(i+(q+.5)/4)/FPS)/(FPS*4)
    return indices

def run(cmd):
    subprocess.run(cmd,check=True,cwd=ROOT)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--keep-work',action='store_true',help='Retain intermediate clips in output/work')
    args=parser.parse_args()
    ff=shutil.which('ffmpeg')
    if not ff: sys.exit('FFmpeg missing; install ffmpeg with minterpolate and libx264.')
    video=ROOT/'media'/'curtain.mp4';audio=ROOT/'media'/'reference_audio.m4a';gfx=ROOT/'graphics'
    assets=[gfx/'snow_far.png',gfx/'snow_mid.png',gfx/'snow_near.png',gfx/'bokeh.png',gfx/'title.png',gfx/'pine.png']
    for p in [video,audio]+assets:
        if not p.is_file():sys.exit(f'Missing: {p}')
    out=ROOT/'output';out.mkdir(exist_ok=True)
    specs=[(1.0,67),(3.7,51),(5.2,52),(6.32,39)] # frame boundaries: 0,67,118,170,209
    if args.keep_work:
        work=out/'work';work.mkdir(exist_ok=True);temp=None
    else:
        temp=tempfile.TemporaryDirectory(prefix='pink-flow-');work=Path(temp.name)
    paths=[]
    try:
        for shot,(start,nframes) in enumerate(specs):
            indices=source_indices(shot,nframes)
            # 0.35s extra input supports forward/backward optical flow at the end.
            duration=indices[-1]/FLOW_FPS+.45
            path=work/f'shot{shot}.mp4';paths.append(path)
            select='+'.join(f'eq(n,{n})' for n in indices)
            filt=f"fps=30,minterpolate=fps=120:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:scd=none,select='{select}',setpts=N/(30*TB)"
            print(f'Optical flow {shot+1}/4: {nframes} frames',flush=True)
            run([ff,'-hide_banner','-loglevel','warning','-y','-ss',str(start),'-t',f'{duration:.3f}','-i',str(video),'-vf',filt,'-frames:v',str(nframes),'-fps_mode','passthrough','-an','-c:v','libx264','-preset','veryfast','-crf','13','-pix_fmt','yuv420p',str(path)])
        cmd=[ff,'-hide_banner','-y','-filter_complex_threads','1']
        for p in paths:cmd+=['-i',str(p)]
        cmd+=['-i',str(audio)]
        for p in assets:cmd+=['-loop','1','-framerate','30','-i',str(p)]
        f=[]
        for i,(_,n) in enumerate(specs):
            base=[1.06,1.08,1.04,1.32][i];delta=[.035,.025,.025,.020][i]
            # Same smoothstep family as the speed curves; no beat punch/scale pulses.
            z=f'{base}+{delta}*(on/{n})*(on/{n})*(3-2*on/{n})'
            f.append(f"[{i}:v]scale=1080:1920:flags=lanczos,zoompan=z='{z}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s=1080x1920:fps=30,setsar=1,trim=end_frame={n},setpts=PTS-STARTPTS[v{i}]")
        f += [
          '[v0][v1][v2][v3]concat=n=4:v=1:a=0,setpts=N/(30*TB),hqdn3d=1.2:1.2:3:3,eq=contrast=1.02:saturation=1.04:brightness=0.005,colorbalance=rs=-0.015:bs=0.025:rh=0.01:bh=-0.01,unsharp=5:5:0.20:3:3:0,vignette=PI/6[grade]',
          '[8:v]format=rgba,fade=t=in:st=0.20:d=0.70:alpha=1[light]',
          '[grade][light]overlay=0:0:shortest=1[bokeh]',
          "[bokeh][5:v]overlay=x=0:y='6*sin(2*PI*t/6.9667)':shortest=1[far]",
          "[far][6:v]overlay=x=0:y='10*sin(2*PI*t/6.9667)':shortest=1[mid]",
          "[mid][7:v]overlay=x=0:y='14*sin(2*PI*t/6.9667)':shortest=1[snow]",
          '[snow][10:v]overlay=0:0:shortest=1[edges]',
          '[9:v]format=rgba,fade=t=in:st=5.667:d=0.30:alpha=1,fade=t=out:st=6.40:d=0.16:alpha=1[text]',
          '[edges][text]overlay=0:0:shortest=1[titled]',
          "[titled]drawbox=x=0:y=0:w=iw:h=ih:color=white@0.12:t=fill:enable='between(t,3.933,3.967)'[fx]",
          '[fx]split=2[full][first]',
          '[first]trim=start_frame=0:end_frame=1,setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop_duration=7,format=rgba,fade=t=in:st=6.56:d=0.34:alpha=1[loop]',
          '[full][loop]overlay=0:0:shortest=1,format=yuv420p[video]',
          '[4:a:0]atrim=0:6.966667,asetpts=PTS-STARTPTS[audio]'
        ]
        dest=out/'pink_xmas_final.mp4'
        cmd+=['-filter_complex',';'.join(f),'-map','[video]','-map','[audio]','-frames:v','209','-r','30','-c:v','libx264','-profile:v','high','-preset','veryfast','-b:v','15M','-maxrate','18M','-bufsize','30M','-pix_fmt','yuv420p','-c:a','aac','-b:a','320k','-movflags','+faststart',str(dest)]
        print('Finishing 1080x1920 render...',flush=True);run(cmd);print('Done:',dest)
    except subprocess.CalledProcessError as e:
        sys.exit(f'FFmpeg failed (exit {e.returncode}); see log above.')
    finally:
        if temp:temp.cleanup()

if __name__=='__main__':main()
