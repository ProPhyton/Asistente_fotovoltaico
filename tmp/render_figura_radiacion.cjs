const sharp = require('C:/Users/gkbm2/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/sharp');
const path = require('path');
const base = path.resolve(__dirname, '..', 'output', 'figuras');
sharp(path.join(base, 'radiacion_solar_efecto_fotovoltaico.svg'), { density: 225 })
  .png()
  .withMetadata({ density: 300 })
  .toFile(path.join(base, 'radiacion_solar_efecto_fotovoltaico.png'))
  .then(info => console.log(JSON.stringify({width:info.width, height:info.height, file:path.join(base, 'radiacion_solar_efecto_fotovoltaico.png')})))
  .catch(error => { console.error(error.message); process.exit(1); });
