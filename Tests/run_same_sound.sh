#!/bin/zsh
# Needs the Release library ("BlastTracker - Shared Code", Release). Tests/run_same_sound.sh make|check <folder> [drums...]
set -e
cd "$(dirname "$0")/.."
OUT="${TMPDIR:-/tmp}/pig_same_sound"
DEVELOPER_DIR=/Applications/Xcode.app/Contents/Developer xcrun clang++ -std=c++20 -O2 \
  -DNDEBUG=1 -D_NDEBUG=1 -DJUCE_GLOBAL_MODULE_SETTINGS_INCLUDED=1 -DJUCE_STANDALONE_APPLICATION=0 \
  -DJucePlugin_Build_VST=0 -DJucePlugin_Build_VST3=0 -DJucePlugin_Build_AU=0 -DJucePlugin_Build_AUv3=0 \
  -DJucePlugin_Build_AAX=0 -DJucePlugin_Build_Standalone=0 -DJucePlugin_Build_Unity=0 -DJucePlugin_Build_LV2=0 \
  -DJUCE_MODULE_AVAILABLE_juce_audio_utils=1 -DJUCE_MODULE_AVAILABLE_juce_gui_extra=1 \
  -include JuceLibraryCode/JucePluginDefines.h -IJuceLibraryCode -I../../JUCE/modules -mmacosx-version-min=12 \
  Tests/SameSound.cpp Builds/MacOSX/build/Release/libBlastTracker.a \
  -framework Accelerate -framework AudioToolbox -framework AudioUnit -framework Cocoa -framework CoreAudio \
  -framework CoreAudioKit -framework CoreMIDI -framework DiscRecording -framework Foundation -framework IOKit \
  -framework Metal -framework MetalKit -framework QuartzCore -framework Security -framework WebKit \
  -framework UniformTypeIdentifiers -o "$OUT"
"$OUT" "$@"
