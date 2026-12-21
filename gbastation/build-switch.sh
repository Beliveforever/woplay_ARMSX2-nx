#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export DEVKITPRO=${DEVKITPRO:-/opt/devkitpro}
export PATH="$DEVKITPRO/portlibs/switch/bin:$DEVKITPRO/tools/bin:$DEVKITPRO/devkitA64/bin:/usr/bin:$PATH"
jobs=${BUILD_JOBS:-8}
python=${PYTHON3:-python3}
mesa="$PWD/switch/deps/switch_mesa_sdk"
if [[ -n ${ARMSX2_SWITCH_MESA_SDK_ZIP:-} ]]; then
    bash switch/deps/prepare_mesa_sdk_switch.sh "$ARMSX2_SWITCH_MESA_SDK_ZIP" "$mesa"
fi
bash switch/deps/prepare_mesa_sdk_switch.sh --check "$mesa"
build=${SWITCH_BUILD_DIR:-build-switch-vulkan}
sdk="$PWD/woplay-sdk/build/native-vulkan-switch"
cross=(-G Ninja "-DCMAKE_TOOLCHAIN_FILE=$DEVKITPRO/cmake/Switch.cmake" -DCMAKE_BUILD_TYPE=Release)
cmake -S woplay-sdk/tools/cores/native -B "$sdk" "${cross[@]}" -DCMAKE_POLICY_VERSION_MINIMUM=3.5 \
    "-DWOPLAY_PS2_VK_DISPATCH=$PWD/gbastation/ps2-vk-dispatch.h" \
    "-DGLSLC=$(command -v glslc)" "-DWOPLAY_MESA=$mesa" -DWOPLAY_SIMPLE_VULKAN=ON -DWOPLAY_NX_HOST_MENU=OFF -DWOPLAY_PS2_EFFECTS=ON
cmake --build "$sdk" --parallel "$jobs" --target woplay_nx_module woplay_vulkan_menu_bundle
version=$("$python" -c 'import json;print(json.load(open("gbastation/module.json"))["version"])')
cmake -S . -B "$build" "${cross[@]}" -DARMSX2_SWITCH_RENDERER=vulkan \
    "-DARMSX2_VERSION=$version" -DENABLE_TESTS=OFF -DCMAKE_DISABLE_PRECOMPILE_HEADERS=ON \
    "-DSWITCH_MESA_SDK_ROOT=$mesa" "$@"
cmake --build "$build" --parallel "$jobs" --target yadokari_nro
"$python" -B woplay-sdk/tools/cores/native/package.py . switch "$build/switch/app/armsx2_vulkan.nro" \
    "${WOPLAY_PACKAGE:-$build/WoPlay-armsx2-$version-Switch.zip}"
