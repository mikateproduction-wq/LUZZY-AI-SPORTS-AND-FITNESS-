const { getDefaultConfig } = require("expo/metro-config");

const config = getDefaultConfig(__dirname);
// Lecteur 3D des exercices (.html) et ses données compressées (.bin), embarqués dans l'app.
for (const ext of ["html", "bin"]) {
  if (!config.resolver.assetExts.includes(ext)) config.resolver.assetExts.push(ext);
}

module.exports = config;
