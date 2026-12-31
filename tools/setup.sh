#!/bin/bash
# Installs everything a new cloud session needs (Ubuntu 24.04, root), then checks it.
#   bash tools/setup.sh          Python + Blender library, Unity 6000.0.23f1 with the Android textures, licence
#   bash tools/setup.sh --web    the same plus Unity's web build module (1 GB more)
#   bash tools/setup.sh --check  only the report at the end
# The tools that build an APK (SDK, NDK, Java) are not installed here: the cloud environment "showroom-halls-template"
# brings them. Everything else works without them: halls, bakes, phone pictures, the walk and the web version.
# Safe to repeat: what is already there is skipped. Every download is compared with its checksum.
# The licence reads UNITY_EMAIL and UNITY_PASSWORD from the environment and prints neither.
cd "$(dirname "$0")/.." || exit 1
V=6000.0.23f1
HOME_U=${UNITY_HOME:-/opt/unity}; ROOT=$HOME_U/$V; ENGINES=$ROOT/Editor/Data/PlaybackEngines; AP=$ENGINES/AndroidPlayer
U=https://download.unity3d.com/download_unity/1c4764c07fb4
DL=$HOME_U/dl; D=$HOME_U/stage; PY=work/venv/bin/python
WEB=0; ONLY=0
for a in "$@"; do case $a in --web) WEB=1;; --check) ONLY=1;; *) sed -n 2,5p "$0"; exit 1;; esac; done

get() { curl -sS --fail --retry 4 --retry-all-errors -o "$DL/$1" "$2"; }

system() {
  export DEBIAN_FRONTEND=noninteractive
  apt-get update -qq || true
  apt-get install -y -qq cpio p7zip-full xz-utils xvfb libgtk-3-0t64 libnss3 libasound2t64 libgbm1 libglu1-mesa \
    mesa-vulkan-drivers libxi6 libxkbcommon0 libsm6 libxrender1 libxfixes3 >/dev/null
}
python_tools() {
  [ -x $PY ] && $PY -c "import bpy, cv2, scipy, OpenEXR, pyoidn, PIL" 2>/dev/null && return 0
  mkdir -p work
  if command -v uv >/dev/null; then uv venv -q --python 3.13 --clear work/venv && uv pip install -q -p $PY -r requirements.txt
  else python3.13 -m venv work/venv && $PY -m pip install -q -r requirements.txt; fi
}
# Unpacks while downloading, then checks the md5; one retry from a clean folder.  unpack <url> <md5> <folder> <file that must exist>
unpack() {
  local i sum=$DL/$(basename "$1").md5
  for i in 1 2; do
    find "$3" -mindepth 1 -delete                             # a second try starts clean
    curl -sS --fail "$1" | tee >(md5sum > "$sum") | tar -xJ -C "$3"
    sleep 1
    grep -q "^$2" "$sum" && [ -e "$4" ] && return 0
  done
  return 1
}
editor() { [ -x $ROOT/Editor/Unity ] || { mkdir -p $D/editor && unpack $U/LinuxEditorInstaller/Unity.tar.xz 41ade210668ecff6bd3c74b567fa54ea $D/editor $D/editor/Editor/Unity; }; }
web() {
  [ $WEB = 0 ] || [ -d $ENGINES/WebGLSupport ] && return 0
  mkdir -p $D/web && unpack $U/LinuxEditorTargetInstaller/UnitySetup-WebGL-Support-for-Editor-$V.tar.xz 086e61e8ce1507f55578f08a663b28a9 \
    $D/web $D/web/Editor/Data/PlaybackEngines/WebGLSupport/UnityEditor.WebGL.Extensions.dll
}
android() {
  [ -d $AP ] && return 0
  local f=UnitySetup-Android-Support-for-Editor-$V.pkg
  get mod.pkg $U/MacEditorTargetInstaller/$f || return 1
  echo "1a72d7600ca7ae6b5df6fe2f6f3b9452  $DL/mod.pkg" | md5sum -c --quiet || return 1
  until [ -e $DL/apt.done ]; do sleep 1; done              # 7z and cpio come from apt
  mkdir -p $D/AP && 7z x -y -so $DL/mod.pkg 'Payload~' 2>/dev/null | (cd $D/AP && cpio -idm --quiet)
  [ -e $D/AP/UnityEditor.Android.Extensions.dll ]
}
install() {
  mkdir -p "$DL" "$D" "$ROOT"
  local pids=() names=() ok=1 i
  run() { names+=("$1"); shift; "$@" & pids+=($!); }
  { system; r=$?; touch $DL/apt.done; exit $r; } & pids+=($!); names+=("system packages")
  run "Python and Blender" python_tools
  run "Unity editor" editor
  run "Unity web module" web
  run "Unity Android module" android
  for i in "${!pids[@]}"; do wait "${pids[$i]}" || { ok=0; echo "FAILED: ${names[$i]}" >&2; }; done
  # Put the parts together only when all of them arrived whole.
  if [ $ok = 1 ]; then
    [ -d $D/editor/Editor ] && mv $D/editor/Editor $ROOT/
    [ -d $D/web/Editor ] && mv $D/web/Editor/Data/PlaybackEngines/WebGLSupport $ENGINES/
    [ -d $D/AP ] && mv $D/AP $AP
  fi
  rm -rf "$DL" "$D"
}
# The finished Unity files are kept in builds/<hall>/unity; export, preview and check look for them in halls/<hall>/unity.
finished_halls() {
  local b h
  for b in builds/*/unity; do h=halls/$(basename "$(dirname "$b")"); [ -d "$h" ] && [ ! -d "$h/unity" ] && cp -r "$b" "$h/unity"; done
  return 0
}
licence() {
  [ -n "$UNITY_EMAIL" ] && [ -n "$UNITY_PASSWORD" ] || { echo "UNITY_EMAIL and UNITY_PASSWORD are not set in the environment"; return 1; }
  $ROOT/Editor/Data/Resources/Licensing/Client/Unity.Licensing.Client --activate-all --include-personal \
    --username "$UNITY_EMAIL" --password "$UNITY_PASSWORD" >/dev/null 2>&1
}

report() {
  local bad=0
  line() { if [ "$2" = 0 ]; then echo "OK       $1"; else echo "MISSING  $1"; bad=1; fi; }
  $PY -c "import bpy, cv2, scipy, OpenEXR, pyoidn, PIL; assert bpy.app.version_string.startswith('5.3.1')" >/dev/null 2>&1; line "Python 3.13 with Blender 5.3.1" $?
  $PY showroom.py check >/dev/null 2>&1; line "project check (showroom.py check)" $?
  [ -x $ROOT/Editor/Unity ]; line "Unity $V" $?
  [ -e $AP/UnityEditor.Android.Extensions.dll ]; line "Unity Android module (phone pictures)" $?
  if [ $WEB = 1 ] || [ -d $ENGINES/WebGLSupport ]; then [ -d $ENGINES/WebGLSupport/BuildTools ]; line "Unity web module" $?; fi
  licence; line "Unity licence (Personal)" $?
  if $AP/NDK/toolchains/llvm/prebuilt/linux-x86_64/bin/clang++ --version >/dev/null 2>&1 && [ -d $AP/SDK ] && $AP/OpenJDK/bin/java -version >/dev/null 2>&1
  then echo "OK       APK tools"
  else echo "NO APK   the APK tools are missing. For an APK start the session in the environment showroom-halls-template"; fi
  [ $bad = 0 ] && echo "READY" || { echo "NOT READY"; return 1; }
}

[ $ONLY = 1 ] || { install; finished_halls; }
report
