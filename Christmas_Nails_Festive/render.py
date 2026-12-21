#!/usr/bin/env python3
"""Render the Christmas nails reel using Python's standard library and FFmpeg."""
import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MEDIA = ROOT / 'media'
GFX = ROOT / 'graphics'

def main():
    parser = argparse.ArgumentParser(description='Render the Christmas nails reel')
    parser.add_argument('--check-frame', action='store_true', help='Write a single test frame rather than a video')
    parser.add_argument('--at', type=float, default=0.3, help='Time in seconds for --check-frame (0 to under 7)')
    args = parser.parse_args()
    if args.check_frame and not 0 <= args.at < 7:
        parser.error('--at must be between 0 and 7 seconds')
    ffmpeg = shutil.which('ffmpeg')
    if not ffmpeg:
        sys.exit('FFmpeg not found. Install ffmpeg first; see README_FA.md.')
    refs = list((ROOT / 'reference').glob('*.mp4'))
    if len(refs) != 1:
        sys.exit('Expected exactly one MP4 in reference/.')
    files = [MEDIA / 'VID_20261221_122024_102.mp4', ROOT / 'processed' / 'detail_blur.mp4',
             ROOT / 'processed' / 'IMG_20261221_002800_405.jpg', ROOT / 'processed' / 'IMG_20261221_003735_151.jpg',
             ROOT / 'processed' / 'IMG_20261221_122037_649.jpg', refs[0], GFX / 'hook.png', GFX / 'detail.png', GFX / 'end.png', GFX / 'frame.png', GFX / 'snow.png', GFX / 'candy.png', GFX / 'gift.png', GFX / 'star0.png', GFX / 'star1.png', GFX / 'star2.png']
    for path in files:
        if not path.is_file():
            sys.exit(f'Missing input: {path}')
    outdir = ROOT / 'output'
    outdir.mkdir(exist_ok=True)
    output = outdir / ('check.png' if args.check_frame else 'christmas_festive.mp4')
    cmd = [ffmpeg, '-hide_banner', '-y', '-filter_complex_threads', '1',
           '-ss', '1.0', '-i', str(files[0]), '-i', str(files[1])]
    for path in files[2:5]:
        cmd += ['-loop', '1', '-framerate', '30', '-i', str(path)]
    cmd += ['-i', str(files[5])]
    for path in files[6:]:
        cmd += ['-loop', '1', '-framerate', '30', '-i', str(path)]
    # Cues 1.333, 3.033, 4.733, 5.6 seconds are frame-rounded onset candidates.
    # Reference audio remains continuous and the two source videos are silent.
    grade = 'eq=contrast=1.035:brightness=0.012:saturation=1.07,unsharp=5:5:0.30:3:3:0.0'
    filters = []
    for i, frames in enumerate((40, 51)):
        filters.append(f'[{i}:v]fps=30,scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280,setsar=1,{grade},trim=end_frame={frames},setpts=PTS-STARTPTS[v{i}]')
    for i, frames in zip(range(2,5), (51,26,42)):
        filters.append(f"[{i}:v]scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280,zoompan=z='min(1.055,1+on*0.0007)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=720x1280:fps=30,setsar=1,{grade},trim=end_frame={frames},setpts=PTS-STARTPTS[v{i}]")
    filters += [
        '[v0][v1][v2][v3][v4]concat=n=5:v=1:a=0[base]',
        "[base][10:v]overlay=x=0:y='-1280+mod(t*100,1280)':shortest=1[snow]",
        '[snow][9:v]overlay=0:0:shortest=1[framed]',
        "[framed][13:v]overlay=0:0:enable='between(t,0.44,1.15)+between(t,3.10,3.36)':shortest=1[sp1]",
        "[sp1][14:v]overlay=0:0:enable='between(t,2.18,2.48)+between(t,4.18,4.45)':shortest=1[sp2]",
        "[sp2][15:v]overlay=0:0:enable='between(t,4.72,5.02)+between(t,5.60,5.90)':shortest=1[sp3]",
        "[sp3][6:v]overlay=0:0:enable='between(t,0.65,1.62)':shortest=1[t1]",
        "[t1][7:v]overlay=0:0:enable='between(t,3.12,4.62)':shortest=1[t2]",
        "[t2][8:v]overlay=0:0:enable='between(t,5.75,6.88)':shortest=1[t3]",
        "[t3][11:v]overlay=x=0:y='if(lt(t,0.12),0,if(lt(t,0.68),-1280*(t-0.12)/0.56,-1280))':shortest=1[t4]",
        "[t4][12:v]overlay=x=0:y='if(lt(t,5.6),1280,if(lt(t,6.05),1280-1280*(t-5.6)/0.45,0))':shortest=1,format=yuv420p[composite]"
    ]
    if args.check_frame:
        filters.append(f"[composite]select='gte(t,{args.at:.3f})'[video]")
    else:
        filters.append('[composite]null[video]')
    if not args.check_frame:
        filters.append('[5:a:0]atrim=0:7,asetpts=PTS-STARTPTS,afade=t=out:st=6.8:d=0.2[audio]')
    cmd += ['-filter_complex', ';'.join(filters), '-map', '[video]']
    if args.check_frame:
        cmd += ['-frames:v', '1', '-update', '1', str(output)]
    else:
        cmd += ['-map', '[audio]', '-t', '7', '-r', '30', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', str(output)]
    print('Output:', output, flush=True)
    try:
        subprocess.run(cmd, check=True, cwd=ROOT)
    except subprocess.CalledProcessError as exc:
        sys.exit(f'FFmpeg failed (exit {exc.returncode}). See errors above.')
    print('Done:', output)

if __name__ == '__main__':
    main()
