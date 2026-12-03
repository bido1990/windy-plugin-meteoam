import type { ExternalPluginConfig } from '@windy/interfaces';

const config: ExternalPluginConfig = {
    name: 'windy-plugin-meteoam',
    version: '0.1.0',
    icon: '🛰️',
    title: 'MeteoAM Satellite',
    description: 'Nefoanalisi e top delle nubi MeteoAM via meteoam-proxy.',
    author: 'Guido Maestripieri',
    repository: 'https://github.com/bido1990/windy-plugin-meteoam',
    desktopUI: 'rhpane',
    desktopWidth: 420,
    mobileUI: 'fullscreen',
    routerPath: '/meteoam',
    private: true,
};

export default config;
