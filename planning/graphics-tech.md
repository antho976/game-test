# Graphics tech: what can make the game more real on this card

Checked 2026-12-13. Goal: 1440p at 30 fps on the RTX 4070 (12 GB), on Linux, without losing the art style. Nothing here is built yet.

| Tech | What it gives | Can we use it now? |
|---|---|---|
| **NVIDIA Neural Texture Compression** (the one you remembered) | Much smaller textures in memory. In one tested scene: 303 MiB instead of 2,041 MiB | Not yet. It is real and runs on Linux, but still a beta kit, and I found no plugin for Unreal 5.9. The reading cost was 7 to 36% more frame time on RTX 50 cards; nobody published RTX 40 numbers |
| **Nanite** | Film-dense models, only the visible triangles are drawn | Yes. On for the new places. Leaves and grass are still experimental |
| **RTX Mega Geometry** | Ray tracing against that dense geometry | No. Only in NVIDIA's own version of Unreal, which stops at 5.7, and Linux is not mentioned. Epic's own answer (ray tracing Nanite directly) is experimental |
| **Path tracing** | Every bounce of light followed, the most real there is | Epic's is for still pictures and film, far too slow to play. A light version needs DLSS or another noise cleaner first |
| **MegaLights** | Many lights with real shadows at a fixed cost | Worth a test. Epic calls it ready since 5.8. Linux is not mentioned either way |
| **Lumen with hardware ray tracing** | Better bounced light and reflections | Worth a test. Works on Linux with RTX 2000 and newer |
| **DLSS** | Sharper picture from fewer pixels | Not out of the box, but possible. Only NVIDIA's Unreal plugin is Windows only. Its DLSS kit has Linux files for upscaling, ray reconstruction and frame generation, so we would have to write the connection to Unreal ourselves. One forum thread says ray reconstruction does not run on native Linux. Until then we stay on TSR, Unreal's own |

## Order I would do it in
1. Give the engine the memory this card has, then measure at 1440p.
2. Try MegaLights and hardware Lumen, one at a time, and keep what still makes 30 fps.
3. Dense scanned-quality models through Nanite for what the camera gets close to.
4. DLSS upscaling through NVIDIA's Linux kit. Its licence limits changing and passing on the files, and asks for their logo and a notice before a game is sold, so read it before the real game.
5. Only then light path tracing, if 30 fps still holds.
6. Neural textures: try it on one set of materials when a plugin for our Unreal version exists. Until then 12 GB is enough if the places load one at a time.

## Sources
- Neural textures: github.com/NVIDIA-RTX/RTXNTC, pcgameshardware.de (the test with the numbers above)
- Mega Geometry: developer.nvidia.com, the NVIDIA RTX branch of Unreal
- Nanite, MegaLights, Lumen, TSR: Epic's Unreal 5.9 documentation
- DLSS on Linux: github.com/NVIDIA/DLSS, forums.developer.nvidia.com
