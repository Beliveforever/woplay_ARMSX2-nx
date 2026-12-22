#pragma once
#include <string>

#if defined(__SWITCH__) && !defined(__SWITCH2__)
#define WOPLAY_GAME_HUD
#include "VMManager.h"
#include "../../woplay-sdk/tools/cores/native/nx_module.h"
namespace PlayHUD
{
	inline bool Active() { return wo_nx_active(); }
	inline bool Turbo() { return VMManager::GetLimiterMode() == LimiterModeType::Turbo; }
	inline const char* Shortcut() { return wo_option("Hotkeys/OpenPauseMenu", "ZL+ZR"); }
	inline std::string Fonts() { return std::string(wo_module_dir()) + "/ui/assets/fonts/"; }
}
#elif defined(_WIN32) && defined(ENABLE_LIBRETRO)
#define WOPLAY_GAME_HUD
#include "common/RedtapeWindows.h"
#include <filesystem>
namespace PlayHUD
{
	inline bool Active()
	{
		static const bool active = GetModuleHandleW(L"armsx2_woplay.dll") != nullptr;
		return active;
	}
	inline const char* Shortcut() { return "F1"; }
	inline std::string Fonts()
	{
		auto path = (std::filesystem::path(_wgetenv(L"WOPLAY_PS2_RESOURCES")) / "fonts/").u8string();
		return {reinterpret_cast<const char*>(path.data()), path.size()};
	}
	inline bool Turbo()
	{
		using Query = bool (*)();
		static const auto query = reinterpret_cast<Query>(GetProcAddress(GetModuleHandleW(L"armsx2_woplay.dll"), "wo_ps2_turbo"));
		return query && query();
	}
}
#else
namespace PlayHUD
{
	inline bool Active() { return false; }
}
#endif
