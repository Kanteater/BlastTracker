#!/bin/zsh
# After installing the plugin:  Tests/run_vst3_outputs.sh [path to the .vst3]
set -e
cd "$(dirname "$0")/.."
OUT="${TMPDIR:-/tmp}/pig_vst3_outputs"
DEVELOPER_DIR=/Applications/Xcode.app/Contents/Developer xcrun clang++ -std=c++20 -O1 -w -DRELEASE=1 \
  -I../../JUCE/modules/juce_audio_processors/format_types/VST3_SDK -I../../JUCE/modules/juce_audio_processors_headless/format_types/VST3_SDK \
  Tests/Vst3Outputs.cpp -framework CoreFoundation -o "$OUT"
"$OUT" "${1:-$HOME/Library/Audio/Plug-Ins/VST3/BlastTracker.vst3}"
