#!/usr/bin/env python3
"""One-clip nail reel: no stickers, overlays or additional footage."""
from pathlib import Path
import argparse
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--check-frame', action='store_true')
    p.add_argument('--at', type=float, default=0.5)
    args = p.parse_args()
    if not 0 <= args.at < 7:
        p.error('--at must be between 0 and 7 seconds')
    ff = shutil.which('ffmpeg')
    if not ff:
        sys.exit('FFmpeg not found. Install it first: pkg install ffmpeg')
    video = ROOT / 'media' / 'curtain.mp4'
    audio = ROOT / 'media' / 'reference_audio.m4a'
    for file in (video, audio):
        if not file.exists():
            sys.exit(f'Missing: {file}')
    out = ROOT / 'output'
    out.mkdir(exist_ok=True)
    output = out / ('check.png' if args.check_frame else 'nails_curtain_edit.mp4')
    cmd = [ff, '-hide_banner', '-y', '-filter_complex_threads', '1', '-i', str(video), '-i', str(audio)]
    # Frame-exact cuts approximately follow onset candidates in the reference audio.
    # All shots are from the same source; the curtain remains unblurred.
    segments = [(1.0,40),(3.0,26),(4.1,25),(5.0,26),(5.9,25),(6.8,26),(7.7,42)]
    filters = ['[0:v]split=7' + ''.join(f'[s{i}]' for i in range(7))]
    for i,(start,frames) in enumerate(segments):
        # A punch-in starts on each cue, then eases out; alternate intensity.
        strength = .12 if i in (1,3,5) else .07
        z = f"1.025+{strength}*max(0,1-on/9)*max(0,1-on/9)+0.025*on/{frames}"
        filters.append(f"[s{i}]trim=start={start}:duration={frames/30:.6f},setpts=PTS-STARTPTS,fps=30,scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280,zoompan=z='{z}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s=720x1280:fps=30,setsar=1,trim=end_frame={frames},setpts=PTS-STARTPTS[v{i}]")
    filters.append(''.join(f'[v{i}]' for i in range(7)) + 'concat=n=7:v=1:a=0,setpts=N/(30*TB),eq=contrast=1.045:brightness=0.006:saturation=1.12,unsharp=5:5:0.30:3:3:0,split=2[sharp][glowsrc]')
    filters.append('[glowsrc]gblur=sigma=12[glow]')
    filters.append("[sharp][glow]blend=all_mode=screen:all_opacity=0.10[graded]")
    # 1–2 frame light hits and brief motion trails, not imported designs.
    cuts = (1.333, 2.2, 3.033, 3.9, 4.733, 5.6)
    flashes = '+'.join(f'between(t,{t:.3f},{t+.045:.3f})' for t in cuts)
    trails = '+'.join(f'between(t,{t:.3f},{t+.13:.3f})' for t in cuts)
    filters.append(f"[graded]tmix=frames=3:weights='1 2 1':enable='{trails}',setpts=N/(30*TB),drawbox=x=0:y=0:w=iw:h=ih:color=white@0.16:t=fill:enable='{flashes}',format=yuv420p[composite]")
    if args.check_frame:
        filters.append(f"[composite]select='gte(t,{args.at:.3f})'[video]")
    else:
        filters.append('[composite]null[video]')
        filters.append('[1:a:0]atrim=0:7,asetpts=PTS-STARTPTS,afade=t=out:st=6.8:d=0.2[audio]')
    cmd += ['-filter_complex', ';'.join(filters), '-map', '[video]']
    if args.check_frame:
        cmd += ['-frames:v', '1', '-fps_mode', 'passthrough', '-update', '1', str(output)]
    else:
        cmd += ['-map', '[audio]', '-t', '7', '-r', '30', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', str(output)]
    print('Output:', output, flush=True)
    try:
        subprocess.run(cmd, check=True, cwd=ROOT)
    except subprocess.CalledProcessError as e:
        sys.exit(f'FFmpeg failed (exit {e.returncode}); see message above.')
    print('Done:', output)

if __name__ == '__main__':
    main()
