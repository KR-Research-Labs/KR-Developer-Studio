# KR Blender Studio 1.3.0
Local Blender MCP tool plugin. Install from the top-level INSTALL.ps1 to generate the machine-specific mcp_config.json. The installed plugin uses the H: portable runtime and native C++20 bridge. Use the bundled kr-blender-studio skill for an asset-production workflow.

`import_asset` imports a local absolute `.obj`, `.glb` or `.gltf` file into an
existing project scene and returns the imported mesh and armature objects.

For imported production assets use this order: `inspect_asset` →
`normalize_asset` → `import_pbr_textures` → `ensure_uv` → `generate_lod` /
`bake_texture` → `quality_audit`. PBR texture import accepts a local absolute
directory and recognizes base-color, normal, roughness, metallic, AO and
emission maps from common filename fragments. `retarget_animation` copies
sampled transforms between compatible armatures; `save_pose`, `apply_pose` and
`list_poses` keep a pose library inside the native Blender scene. Always inspect
and audit before export; an audit reports topology, UV/material/weight warnings
and the selected triangle budget but does not replace visual review.

For a compatible KR humanoid, use `generate_idle`, `generate_walk`,
`generate_run`, `generate_jump`, `generate_fly`, `generate_turn` and
`generate_emote` to produce named native Blender Actions. Walk, run, idle and
fly can loop; walk/run/fly optionally include root motion. `setup_foot_ik`
creates local foot targets, `blend_animations` creates an NLA transition, and
`configure_animation_states` / `set_animation_state` provide an explicit
idle-walk-run-jump-fly-turn-emote state map. Use `audit_animation` before
export to check keyed bones, loop closure, root motion and foot drift.

`auto_weight` defaults to an automatic three-stage binding path: Blender heat
weights, then heat weights on a temporary mesh welded at `0.0005` followed by
nearest-face-interpolated vertex-group transfer back to the original mesh, then
Blender envelope weights. The proxy affects only a temporary mesh; original UVs,
materials and topology remain unchanged. The returned report identifies the
accepted method and records rejected attempts. This improves recovery from
common imported-asset topology failures, but cannot prove that arbitrary mesh
topology or an anatomically unsuitable rig will deform correctly; inspect and
audit the final result.

`list_studio_presets` lists eight local presentation environments:
Germany, Japan, Egypt, Brazil, India, Norway, Mexico and Morocco.
`create_country_studio` generates a country-inspired, abstract architectural
studio around an optional character and accepts `neutral`, `science_fiction`,
`fantasy`, `historical` or `contemporary` genre direction. It replaces only the
previous generated country studio, never the character. Use `inspect_studio`
to verify the active preset before rendering.
