#!/bin/bash
# Everything Unity does here, without opening its window. The project is made in work/unity and can be deleted any time.
#   bash tools/unity.sh setup       project from builds/ and dist/, halls set up, doors connected
#   bash tools/unity.sh pictures    pictures with the phone's texture formats, from the cameras of each hall (VIEWS)
#   bash tools/unity.sh flicker     looks for surfaces that flicker and lines that crawl when the visitor moves
#   bash tools/unity.sh walk        builds the tour for this computer and walks through all of it by itself
#   bash tools/unity.sh web         web version in work/unity/Out/site (needs tools/setup.sh --web)
#   bash tools/unity.sh apk         Android app. Only after the user has seen the pictures and said yes.
cd "$(dirname "$0")/.." || exit 1
V=6000.0.23f1; EDITOR=${UNITY_HOME:-/opt/unity}/$V/Editor/Unity; P=$PWD/work/unity; PY=work/venv/bin/python
[ -x "$EDITOR" ] && [ -x $PY ] || { echo "Run first:  bash tools/setup.sh"; exit 1; }

unity() {   # unity <build target> <method>
  local log=$P/Logs/$2.log; mkdir -p "$P/Logs"
  xvfb-run -a "$EDITOR" -batchmode -force-glcore -projectPath "$P" -buildTarget "$1" -executeMethod "ShowroomBuild.$2" -logFile "$log" >/dev/null 2>&1
  local code=$?
  grep -E 'error CS|SETUP|MIRROR|TABLE|TOUR OK|FORMAT|PICTURE|BUILD_RESULT|Shader error|^[A-Za-z]*Exception' "$log" | cut -c1-200 | awk '!seen[$0]++' | head -60
  [ $code = 0 ] || { echo "FAILED ($2, code $code). Log: $log"; exit 1; }
}
project() {
  mkdir -p "$P/Packages" "$P/ProjectSettings" "$P/Assets/Tools/Editor"
  [ -f "$P/ProjectSettings/ProjectVersion.txt" ] || echo "m_EditorVersion: $V" > "$P/ProjectSettings/ProjectVersion.txt"
  cat > "$P/Packages/manifest.json" <<'J'
{"dependencies":{"com.unity.render-pipelines.universal":"17.0.3","com.unity.ugui":"2.0.0","com.unity.modules.physics":"1.0.0","com.unity.modules.androidjni":"1.0.0","com.unity.modules.imageconversion":"1.0.0","com.unity.modules.screencapture":"1.0.0"}}
J
  rm -f "$P"/Assets/Tools/Editor/*.cs; cp tools/unity/Editor/*.cs "$P/Assets/Tools/Editor/"; cp tools/unity/*.cs "$P/Assets/Tools/"
  $PY -m common.pipeline.tour "$P" || exit 1
}
ready() {
  [ -f "$P/Assets/ShowroomTour/Scenes/GalleryHall.unity" ] || { project; unity Android Prepare; unity Android Connect; }
  cp tools/unity/Editor/*.cs "$P/Assets/Tools/Editor/"; cp tools/unity/*.cs "$P/Assets/Tools/"      # the tests as they are now
}

case "$1" in
  setup) project; unity Android Prepare; unity Android Connect;;
  pictures) ready; unity Android Pictures; ls "$P"/Out/pictures;;
  flicker) ready; unity Android Flicker; $PY tools/flicker.py "$P/Out/flicker" || exit 1;;
  walk)
    ready; unity Linux64 Walk
    export VK_ICD_FILENAMES=$(ls /usr/share/vulkan/icd.d/lvp_icd*.json | head -1)
    rm -rf "$P/Out/walk"; timeout 540 xvfb-run -a -s "-screen 0 1280x576x24" "$P/Out/linux/tour" -force-vulkan -screen-fullscreen 0 \
      -screen-width 1280 -screen-height 576 -shots "$P/Out/walk" -logFile "$P/Logs/walk_run.log"; code=$?
    grep -E 'AUTO|Exception' "$P/Logs/walk_run.log" | cut -c1-200; grep -q "AUTO DONE" "$P/Logs/walk_run.log" && [ $code = 0 ] && echo "WALK OK" || { echo "WALK FAILED"; exit 1; };;
  web)
    ready; unity WebGL Web; $PY tools/web/pack.py "$P/Out/web/Build" "$P/Out/site";;
  apk) ready; unity Android Apk; ls -la "$P"/Out/*.apk;;
  *) sed -n 2,9p "$0"; exit 1;;
esac
