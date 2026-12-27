# KR Blender Studio 1.0.0
Local Blender MCP tool plugin. Install from the top-level INSTALL.ps1 to generate the machine-specific mcp_config.json. The installed plugin uses the H: portable runtime and native C++20 bridge. Use the bundled kr-blender-studio skill for an asset-production workflow.

`import_asset` imports a local absolute `.obj`, `.glb` or `.gltf` file into an
existing project scene and returns the imported mesh and armature objects.
