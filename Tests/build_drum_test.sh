#!/bin/zsh
# Builds Tests/DrumTest.cpp against the plugin's own engine. Needs "BlastTracker - Shared Code" (Release) built once, for JUCE.
set -e
cd "$(dirname "$0")/.."
OUT="${TMPDIR:-/tmp}/drum_test"
DEVELOPER_DIR=/Applications/Xcode.app/Contents/Developer xcrun clang++ -std=c++20 -O3 \
  -DNDEBUG=1 -DJUCE_GLOBAL_MODULE_SETTINGS_INCLUDED=1 -DJUCE_STANDALONE_APPLICATION=0 \
  -DJucePlugin_Build_VST=0 -DJucePlugin_Build_VST3=0 -DJucePlugin_Build_AU=0 -DJucePlugin_Build_AUv3=0 \
  -DJucePlugin_Build_AAX=0 -DJucePlugin_Build_Standalone=0 -DJucePlugin_Build_Unity=0 -DJucePlugin_Build_LV2=0 \
  -DJUCE_MODULE_AVAILABLE_juce_audio_utils=1 -DJUCE_MODULE_AVAILABLE_juce_gui_extra=1 \
  -include JuceLibraryCode/JucePluginDefines.h -IJuceLibraryCode -I../../JUCE/modules -mmacosx-version-min=12 \
  Tests/DrumTest.cpp Builds/MacOSX/build/Release/libBlastTracker.a \
  -framework Accelerate -framework AudioToolbox -framework AudioUnit -framework Cocoa -framework CoreAudio \
  -framework CoreAudioKit -framework CoreMIDI -framework DiscRecording -framework Foundation -framework IOKit \
  -framework Metal -framework MetalKit -framework QuartzCore -framework Security -framework WebKit \
  -framework UniformTypeIdentifiers -o "$OUT"
echo "$OUT"
