#!/bin/bash
# $1 text $2 length_scale $3 out.wav
echo "$1" | python3 -m piper -m /mnt/project-files/content/voice/en_US-ljspeech-medium.onnx --length-scale "$2" --noise-scale 0.72 --noise-w-scale 0.9 -f "$3" 2>/dev/null
