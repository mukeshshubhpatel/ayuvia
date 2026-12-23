// Metro config. The app shares plain TypeScript (UI text, API types, date formatting) with the
// website, so Metro also has to watch apps/web/src/lib. Only files with no React or browser code
// may be imported from there: messages.ts, types.ts and format.ts.
const path = require("path");
const { getDefaultConfig } = require("expo/metro-config");

const config = getDefaultConfig(__dirname);
config.watchFolders = [...(config.watchFolders ?? []), path.resolve(__dirname, "../web/src/lib")];
module.exports = config;
