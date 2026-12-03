<div class="plugin__mobile-header">
    {title}
</div>
<section class="plugin__content">
    <div
        class="plugin__title plugin__title--chevron-back"
        on:click={() => bcast.emit('rqstOpen', 'menu')}
    >
        {title}
    </div>

    <div class="bar">
        <select bind:value={product} on:change={load}>
            {#each PRODUCTS as p}
                <option value={p.key}>{p.label}</option>
            {/each}
        </select>
        <button title="Ricarica" on:click={load}>↻</button>
        <button title="Animazione" on:click={togglePlay}>{playing ? '❚❚' : '▶'}</button>
    </div>

    {#if error}
        <p class="err">{error}</p>
    {:else if frames.length}
        <img src={PROXY + frames[idx].url} alt={product} />
        <input
            type="range"
            min="0"
            max={frames.length - 1}
            bind:value={sliderPos}
            on:input={stop}
        />
        <p class="time">{fmt(frames[idx].time)}</p>
    {:else}
        <p>Caricamento...</p>
    {/if}

    <p class="credits">Fonte: Aeronautica Militare - meteoam.it</p>
</section>

<script lang="ts">
    import bcast from '@windy/broadcast';
    import { onDestroy, onMount } from 'svelte';

    import config from './pluginConfig';

    const { title } = config;

    const PROXY = 'https://meteo.gmaestripieri.com';
    const REFRESH_MS = 10 * 60 * 1000;
    const N_FRAMES = 12;
    const FETCH_TIMEOUT_MS = 15000;

    // chiavi = prodotti definiti in PRODUCTS di app.py (meteoam-proxy)
    const PRODUCTS = [
        { key: 'nefo-pisa', label: 'Nefoanalisi Pisa' },
        { key: 'nefo-roma', label: 'Nefoanalisi Roma' },
        { key: 'nefo-milano', label: 'Nefoanalisi Milano' },
        { key: 'nefo-udine', label: 'Nefoanalisi Udine' },
        { key: 'nefo-cagliari', label: 'Nefoanalisi Cagliari' },
        { key: 'nefo-brindisi', label: 'Nefoanalisi Brindisi' },
        { key: 'nefo-trapani', label: 'Nefoanalisi Trapani' },
        { key: 'top-nubi', label: 'Top delle Nubi Italia' },
    ];

    type Frame = { time: string | null; url: string };

    let product = PRODUCTS[0].key;
    let frames: Frame[] = []; // dal più recente al più vecchio (ordine del proxy)
    let sliderPos = 0; // 0 = più vecchio, max = più recente
    let error = '';
    let playing = false;
    let playTimer: ReturnType<typeof setInterval> | undefined;
    let refreshTimer: ReturnType<typeof setInterval> | undefined;
    let loadRequestId = 0;

    $: idx = frames.length ? frames.length - 1 - sliderPos : 0;

    async function load() {
        // ogni chiamata ha un numero: le risposte di chiamate superate vengono ignorate
        const requestId = ++loadRequestId;
        const selected = product;
        const controller = new AbortController();
        const timeout = setTimeout(() => controller.abort(), FETCH_TIMEOUT_MS);
        error = '';
        stop();
        try {
            const r = await fetch(`${PROXY}/sat/${selected}/frames?n=${N_FRAMES}`, {
                signal: controller.signal,
            });
            if (!r.ok) {
                throw new Error(`HTTP ${r.status}`);
            }
            const data: Frame[] = await r.json();
            if (requestId !== loadRequestId) {
                return; // nel frattempo è stato scelto un altro prodotto o è partita una ricarica
            }
            if (!data.length) {
                throw new Error('nessuna immagine disponibile');
            }
            frames = data;
            sliderPos = frames.length - 1; // parte dall'immagine più recente
        } catch (e) {
            if (requestId !== loadRequestId) {
                return;
            }
            frames = [];
            const reason =
                e instanceof DOMException && e.name === 'AbortError'
                    ? `nessuna risposta in ${FETCH_TIMEOUT_MS / 1000} s`
                    : e instanceof Error
                      ? e.message
                      : String(e);
            error = `Proxy non raggiungibile (${reason})`;
        } finally {
            clearTimeout(timeout);
        }
    }

    function togglePlay() {
        if (playing) {
            stop();
        } else {
            start();
        }
    }

    function start() {
        if (!frames.length) {
            return;
        }
        playing = true;
        sliderPos = 0;
        playTimer = setInterval(() => {
            sliderPos = sliderPos >= frames.length - 1 ? 0 : sliderPos + 1;
        }, 600);
    }

    function stop() {
        playing = false;
        if (playTimer) {
            clearInterval(playTimer);
            playTimer = undefined;
        }
    }

    // orario mostrato in ora locale del dispositivo, più UTC tra parentesi
    const fmt = (t: string | null) => {
        if (!t) {
            return '';
        }
        const d = new Date(t);
        const local = d.toLocaleString('it-IT', { dateStyle: 'short', timeStyle: 'short' });
        const utc = d.toISOString().slice(11, 16);
        return `${local} (${utc} UTC)`;
    };

    export const onopen = (_params: unknown) => {
        // nessun parametro gestito: il plugin non dipende dal punto sulla mappa
    };

    onMount(() => {
        load();
        refreshTimer = setInterval(() => {
            if (!playing) {
                load();
            }
        }, REFRESH_MS);
    });

    onDestroy(() => {
        stop();
        if (refreshTimer) {
            clearInterval(refreshTimer);
        }
    });
</script>

<style lang="less">
    .bar {
        display: flex;
        gap: 6px;
        margin-bottom: 8px;
        select {
            flex: 1;
        }
        button {
            padding: 4px 10px;
            cursor: pointer;
        }
    }
    img {
        display: block;
        // 400px = 2x esatto dell'originale 200x200: pixel tutti uguali
        width: 400px;
        max-width: 100%;
        margin: 0 auto;
        border-radius: 6px;
    }
    input[type='range'] {
        width: 100%;
        margin-top: 6px;
    }
    .time {
        text-align: center;
        margin: 4px 0;
        opacity: 0.8;
    }
    .err {
        color: #f66;
    }
    .credits {
        margin-top: 12px;
        font-size: 11px;
        opacity: 0.6;
    }
</style>
