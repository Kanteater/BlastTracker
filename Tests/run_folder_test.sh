#!/bin/zsh
# After building Shared Code (Debug). Works on a fresh copy of the drums every time, never on the real ones.
set -e
cd "$(dirname "$0")/.."
OUT="${TMPDIR:-/tmp}/pig_folder_test"
DEVELOPER_DIR=/Applications/Xcode.app/Contents/Developer xcrun clang++ -std=c++20 -g -O0 \
  -D_DEBUG=1 -DDEBUG=1 -DJUCE_GLOBAL_MODULE_SETTINGS_INCLUDED=1 -DJUCE_STANDALONE_APPLICATION=0 \
  -DJucePlugin_Build_VST=0 -DJucePlugin_Build_VST3=0 -DJucePlugin_Build_AU=0 -DJucePlugin_Build_AUv3=0 \
  -DJucePlugin_Build_AAX=0 -DJucePlugin_Build_Standalone=0 -DJucePlugin_Build_Unity=0 -DJucePlugin_Build_LV2=0 \
  -DJUCE_MODULE_AVAILABLE_juce_audio_utils=1 -DJUCE_MODULE_AVAILABLE_juce_gui_extra=1 \
  -include JuceLibraryCode/JucePluginDefines.h -IJuceLibraryCode -I../../JUCE/modules -mmacosx-version-min=12 \
  Tests/FolderTest.cpp Builds/MacOSX/build/Debug/libBlastTracker.a \
  -framework Accelerate -framework AudioToolbox -framework AudioUnit -framework Cocoa -framework CoreAudio \
  -framework CoreAudioKit -framework CoreMIDI -framework DiscRecording -framework Foundation -framework IOKit \
  -framework Metal -framework MetalKit -framework QuartzCore -framework Security -framework WebKit \
  -framework UniformTypeIdentifiers -o "$OUT"
COPY="$(mktemp -d "${TMPDIR:-/tmp}/folder_test.XXXXXX")"
mkdir "$COPY/drums"
find "$HOME/dev/BlastTracker Drums" -name "*.blastdrum" -exec cp {} "$COPY/drums/" \;
echo "$COPY"
BLASTTRACKER_DRUMS="$COPY/drums" "$OUT"
