// SPDX-FileCopyrightText: 2002-2026 PCSX2 Dev Team
// Copyright(c) 2026: PalindromicBreadLoaf (palindromicbreadloaf@tuta.com)
// SPDX-License-Identifier: GPL-3.0+

#pragma once

#include <string>
#include <vector>

namespace HorizonUsbStorage
{
struct Volume
{
	std::string root;
	std::string label;
	std::string filesystem;
};

bool Initialize();
void Shutdown();

bool IsAvailable();
const std::string& GetError();
std::vector<Volume> GetVolumes();

// A file on a USB drive (umsN:/...) where it is now, waiting up to 10 s for the drives to mount: drives are numbered as
// they mount, so the one that has it can come up under another number. The path itself when no single drive has it.
std::string LocatePath(const std::string& path);

// Returns true once per attach/removal event.
bool ConsumeChange();
} // namespace HorizonUsbStorage
