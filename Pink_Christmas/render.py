#!/usr/bin/env python3
"""Pink Christmas: real footage, procedural edge effects, reference audio."""
from pathlib import Path
import argparse
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check-frame', type=float, default=None)
    args = ap.parse_args()
    if args.check_frame is not None and not 0 <= args.check_frame < 6.96:
        ap.error('check-frame must be in [0,6.96)')
    ff = shutil.which('ffmpeg')
    if not ff: sys.exit('FFmpeg missing: install ffmpeg with libx264')
    video = ROOT/'media'/'curtain.mp4'; audio = ROOT/'media'/'reference_audio.m4a'
    graphics = ROOT/'graphics'
    assets = [graphics/'snow_far.png', graphics/'snow_mid.png', graphics/'snow_near.png', graphics/'bokeh.png', graphics/'title.png']
    for p in [video,audio]+assets:
        if not p.is_file(): sys.exit(f'Missing: {p}')
    cmd = [ff,'-hide_banner','-y','-filter_complex_threads','1','-i',str(video),'-i',str(audio)]
    for p in assets: cmd += ['-loop','1','-framerate','30','-i',str(p)]
    # Frames: 0,16,41,67,93,118,144,170,195,209. 209 frames = 6.9667 s.
    shots = [(7.0,16,1.30,1.0),(1.15,25,1.02,1.0),(2.05,26,1.35,1.0),
             (3.00,26,1.12,1.0),(4.20,25,1.08,.84),(5.30,26,1.02,1.0),
             (6.20,26,1.38,1.0),(7.10,25,1.08,1.0),(7.00,14,1.30,1.0)]
    f=['[0:v]split=9'+''.join(f'[s{i}]' for i in range(len(shots)))]
    for i,(start,frames,base,speed) in enumerate(shots):
        duration=frames/30*speed
        zoom=f'{base}+0.04*max(0,1-on/9)*max(0,1-on/9)'
        f.append(f"[s{i}]trim=start={start}:duration={duration:.6f},setpts=(PTS-STARTPTS)/{speed},fps=30,scale=1080:1920:flags=lanczos,zoompan=z='{zoom}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s=1080x1920:fps=30,setsar=1,trim=end_frame={frames},setpts=PTS-STARTPTS[v{i}]")
    f.append(''.join(f'[v{i}]' for i in range(len(shots))) + "concat=n=9:v=1:a=0,setpts=N/(30*TB),hqdn3d=1.2:1.2:3:3,eq=contrast=1.02:saturation=1.04:brightness='if(lt(t,0.533),-0.07,0.005)':eval=frame,colorbalance=rs=-0.015:bs=0.025:rh=0.010:bh=-0.01,unsharp=5:5:0.20:3:3:0,vignette=PI/6[grade]")
    f += [
      "[grade][5:v]overlay=0:0:shortest=1[bokeh]",
      "[bokeh][2:v]overlay=x=0:y='8*sin(2*PI*t/6.9667)':shortest=1[far]",
      "[far][3:v]overlay=x=0:y='14*sin(2*PI*t/6.9667)':shortest=1[mid]",
      "[mid][4:v]overlay=x=0:y='20*sin(2*PI*t/6.9667)':shortest=1[snow]",
      "[snow][6:v]overlay=0:0:enable='between(t,5.667,6.5)':shortest=1[titled]",
      "[titled]drawbox=x=0:y=0:w=iw:h=ih:color=white@0.20:t=fill:enable='between(t,0.533,0.567)+between(t,3.933,3.967)+between(t,5.667,5.700)'[fx]",
      # Freeze the fully composed first frame and dissolve back to it for the loop.
      '[fx]split=2[full][first]',
      '[first]trim=start_frame=0:end_frame=1,setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop_duration=7,format=rgba,fade=t=in:st=6.5:d=0.4:alpha=1[loop]',
      '[full][loop]overlay=0:0:shortest=1,format=yuv420p[composite]'
    ]
    if args.check_frame is None:
        f += ['[composite]null[video]','[1:a:0]atrim=0:6.966667,asetpts=PTS-STARTPTS[audio]']
    else:
        f += [f"[composite]select='gte(t,{args.check_frame:.3f})'[video]"]
    output=ROOT/'output';output.mkdir(exist_ok=True)
    cmd += ['-filter_complex',';'.join(f),'-map','[video]']
    if args.check_frame is not None:
        dest=output/'check.png'; cmd+=['-frames:v','1','-fps_mode','passthrough','-update','1',str(dest)]
    else:
        dest=output/'pink_xmas_final.mp4';cmd+=['-map','[audio]','-frames:v','209','-r','30','-c:v','libx264','-profile:v','high','-preset','veryfast','-b:v','15M','-maxrate','18M','-bufsize','30M','-pix_fmt','yuv420p','-c:a','aac','-b:a','320k','-movflags','+faststart',str(dest)]
    print('Rendering:',dest,flush=True)
    try: subprocess.run(cmd,check=True,cwd=ROOT)
    except subprocess.CalledProcessError as e: sys.exit(f'FFmpeg failed: {e.returncode}')
    print('Done:',dest)

if __name__=='__main__': main()
