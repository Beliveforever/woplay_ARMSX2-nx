#pragma once
#include <cstddef>
#include <string>

// The Switch's HOME Menu forwarders (the Switch 2 has none): each installs or updates an application whose loader (fwd/)
// starts launcherNro, an existing sdmc:/ NRO, with all four CPU cores.
bool forwarder_create_launcher(const std::string &launcherNro,char *err,std::size_t errSize);
// A game's: the launcher gets "-g <gameKey>" and starts that game. iconPath: a PNG or JPEG, scaled to 256x256.
bool forwarder_create_game(const std::string &launcherNro,const std::string &gameKey,const std::string &name,
                           const std::string &author,const std::string &iconPath,char *err,std::size_t errSize);
