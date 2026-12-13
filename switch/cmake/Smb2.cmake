# libsmb2 connects the games' SMB network shares (switch/storage/SwitchStorage.cpp mounts them as armsmb_<id>:/ paths).
# The same build as the user's other Switch ports (NetherSX2_nx, Dolphin-nx): ITotalJustice's libsmb2 at a pinned
# revision, without Kerberos.
# The launcher links this build of it (the Deko3D core's on the Switch, the Drako3D core's on the Switch 2).

include(FetchContent)

set(ENABLE_EXAMPLES OFF CACHE BOOL "" FORCE)
set(ENABLE_LIBKRB5 OFF CACHE BOOL "" FORCE)
set(ENABLE_GSSAPI OFF CACHE BOOL "" FORCE)

FetchContent_Declare(libsmb2
	GIT_REPOSITORY https://github.com/ITotalJustice/libsmb2.git
	GIT_TAG 867beea093f2863dfddea01945204f724afd6c45)
FetchContent_MakeAvailable(libsmb2)
# (readv and writev come from switch/storage/SwitchPosixCompat.cpp, writev from the Mesa SDK where it is linked; libsmb2's
# AES gets a name of its own)
target_compile_options(smb2 PRIVATE -UNEED_READV -UNEED_WRITEV)
target_compile_definitions(smb2 PRIVATE AES128_ECB_encrypt=smb2_AES128_ECB_encrypt)

message(STATUS "libsmb2 867beea093f2863dfddea01945204f724afd6c45: SMB network shares")
