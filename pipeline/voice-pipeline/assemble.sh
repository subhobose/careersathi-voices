#!/bin/bash
# usage: assemble.sh <tts script> <workdir> <out.mp4>
set -e
TTS=$1; WD=$2; OUT=$3; HERE=$(pwd)
mkdir -p $WD; n=0
while IFS=$'\t' read -r s ls txt; do
  $TTS "$txt" "$ls" $WD/raw$n.wav < /dev/null
  # trim edge silence, normalise format
  ffmpeg -nostdin -y -v error -i $WD/raw$n.wav -af "silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse,aresample=48000" -ac 1 $WD/t$n.wav
  echo "$s $n" >> $WD/map.txt; n=$((n+1))
done < lines.tsv
python3 -I $HERE/build_vo.py $WD
D=$(cat $WD/durs.txt)
python3 -I /mnt/project-files/content/make_short.py $WD/silent.mp4 "$D" | tail -1
T=$(python3 -c "print(sum(map(float,'$D'.split(','))))")
# self-made music bed: soft two-chord pad, slow swell, low-passed
python3 -I $HERE/bed.py $T $WD/bedraw.wav
ffmpeg -nostdin -y -v error -i $WD/bedraw.wav -af "lowpass=f=1800,aecho=0.8:0.6:90|180:0.25|0.15" $WD/bed.wav
# loudness-normalise voice, mix bed ~-24 dB under, duck lightly under voice
ffmpeg -y -v error -i $WD/vo.wav -af "loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000" -ac 2 $WD/von.wav
ffmpeg -y -v error -i $WD/von.wav -i $WD/bed.wav -filter_complex "[1:a]aformat=channel_layouts=stereo,volume=-14dB[b];[b][0:a]sidechaincompress=threshold=0.03:ratio=4:attack=20:release=400[bd];[0:a][bd]amix=inputs=2:duration=first:normalize=0,apad=whole_dur=$T[a]" -map "[a]" -t $T -ar 48000 $WD/mix.wav
ffmpeg -y -v error -i $WD/silent.mp4 -i $WD/mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 160k -movflags +faststart $OUT
ffprobe -v error -show_entries stream=codec_type,duration -of csv=p=0 $OUT
echo durs $D
