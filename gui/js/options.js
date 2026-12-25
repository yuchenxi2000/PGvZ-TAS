// 开关分组和连接前的默认值。连接后使用游戏返回的快照。
window.PGvZOptions = (() => {
    function createCheatOptions(isMobile = false) {
        const switchGroups = {
            resources: ['noSunLimit'],
            common: [
                'autoCollect',
                'runBackground',
                'disableTachieCensor',
                'skipLevelIntro',
                'freePlant',
                'unlockBannedSeeds',
                'unlockRake',
                'noCooldown',
                'plantAnyWhere',
                'infSun',
                'conveyorNoCooling',
                'enableGlove',
                'gloveNoCooling',
                'shovelNoReset',
                'showShovel',
                'enableTrashcan',
                'plantNoDie',
                'zombieNoDie',
                'wontLose',
                'zombieStop',
                'stopSpawning',
                'freezePortal',
                'tasEnabled',
            ],
            features: [
                'disableTalisman',
                'disableNinja',
                'jackInTheBoxNoExplode',
                'jalapenoHeadNoExplode',
                'blowAwayPropeller',
                'blowAwayThrownImp',
                'diamondZenTools',
                'autoRestock',
                'mushroomAwake',
                'cobNoCooling',
                'chomperNoCooling',
                'potatoNoCooling',
                'skillNoCooling',
                'featureThreePeater',
                'butterPult',
                'cobPult',
                'doubleGatlingpea',
                'fullAreaGloomshroom',
                'fullAreaUmbrella',
                'planternAlwaysTransform',
                'marigoldAlwaysThreeDiamonds',
                'hypnoCattailAlwaysHypnotize',
                'allZombiesHypnotizable',
                'scaryPotterNoDelay',
                'zombiquariumNoBrainLimit',
            ],
            scene: [
                'noFog',
                'transScaryPot',
                'visibleGhoul',
                'noCover',
                'showSeedPacketNumbers',
                'showCraterCooldown',
                'showWaveInfo',
                'drawPlantHp',
                'drawPlantCooldown',
                'drawSunProductionCooldown',
                'drawZombieHp',
                'verticalZombieHp',
                'selectZombieHp',
                'drawSquirrel',
            ],
            easterEggs: ['daisyMode', 'danceMode', 'pinataMode', 'mustacheMode', 'superMowerMode', 'futureMode'],
        };

        const optionConfig = [...new Set(Object.values(switchGroups).flat())];
        // 只过滤显示分组，保留完整选项模型供两端同步。
        const hiddenOption = isMobile ? 'runBackground' : 'disableTachieCensor';
        Object.keys(switchGroups).forEach(group => {
            switchGroups[group] = switchGroups[group].filter(item => item !== hiddenOption);
        });
        const cheatOption = Vue.reactive({});
        optionConfig.forEach(item => {
            cheatOption[item] = false;
        });
        cheatOption.autoCollect = true;
        cheatOption.disableTachieCensor = true;
        cheatOption.verticalZombieHp = true;
        return { switchGroups, optionConfig, cheatOption };
    }

    return { createCheatOptions };
})();
