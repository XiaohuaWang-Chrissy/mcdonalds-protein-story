<script lang="ts">
	import TimelineChart, { type ChartEvent, type View } from '#lib/TimelineChart.svelte';
	import Sprite from '#lib/Sprite.svelte';
	import { story, dates, idx } from '#lib/market.ts';

	const last = dates.length - 1;

	// Events on the timeline. `para` = the paragraph that first mentions it.
	const EVENTS = [
		{ para: 2, i0: idx('2026-09-23'), label: 'Sept. 23: NEXT plan detailed at investor day' },
		{ para: 3, i0: idx('2026-07-01'), i1: idx('2026-09-30'), label: 'Q3: U.S. sales at existing restaurants −0.2%' },
		{ para: 6, i0: idx('2026-10-01'), i1: idx('2026-10-31'), label: 'October: Dublin pilot announced' },
		{ para: 13, i0: idx('2026-04-01'), i1: idx('2026-04-30'), label: 'April: protein labels on 17 items' },
		{ para: 19, i0: idx('2026-04-20'), i1: idx('2026-04-30'), label: 'Late April: 10 items under $3, deals dropped' },
		{ para: 23, i0: idx('2026-07-01'), i1: idx('2026-09-30'), label: 'Q3: revenue +1%, net income +9%' },
		{ para: 24, i0: idx('2026-10-07'), color: '#2b6cb0', label: 'Oct. 7: 2026 low' },
		{ para: 24, i0: idx('2026-11-16'), i1: idx('2026-11-20'), label: 'Week ended Nov. 20' }
	];
	// spans that a later, overlapping span replaces
	const HIDE_AFTER: Record<number, number> = { 3: 4, 13: 19, 23: 24 };

	// For each paragraph: where the playhead sits and which slice of the year the chart zooms to.
	const FULL: View = { from: 0, to: last, mode: 'pct' };
	const FULL_USD: View = { from: 0, to: last, mode: 'usd' };
	const NEXT: View = { from: idx('2026-08-17'), to: idx('2026-10-23'), mode: 'usd' };
	const OCT: View = { from: idx('2026-09-14'), to: last, mode: 'usd' };
	const APR: View = { from: idx('2026-03-02'), to: idx('2026-06-01'), mode: 'usd' };
	const LATE_APR: View = { from: idx('2026-04-01'), to: idx('2026-05-29'), mode: 'usd' };
	const END = dates[last];

	const STEPS: [string, View][] = [
		[END, FULL], // 0 headline
		[END, FULL], // 1 lede
		['2026-09-23', NEXT], // 2 NEXT plan
		['2026-09-30', FULL_USD], // 3 low-income customers, Q3 sales
		['2026-09-23', NEXT], ['2026-09-23', NEXT], // 4–5 chicken
		['2026-10-01', OCT], ['2026-10-01', OCT], ['2026-10-01', OCT], ['2026-10-01', OCT], // 6–9 Dublin pilot, costs
		['2026-10-01', OCT], ['2026-10-01', OCT], ['2026-10-01', OCT], // 10–12
		['2026-04-01', APR], ['2026-04-01', APR], ['2026-04-01', APR], ['2026-04-01', APR], // 13–16 GLP-1, labels, Yi
		['2026-04-01', APR], ['2026-04-01', APR], // 17–18
		['2026-04-27', LATE_APR], ['2026-04-27', LATE_APR], ['2026-04-27', LATE_APR], // 19–21 value menu
		['2026-09-30', FULL_USD], ['2026-09-30', FULL_USD], // 22–23 analysts, Q3
		[END, FULL], // 24 vs S&P 500
		[END, FULL] // 25
	];

	// Charts embedded in the article, shown after the given paragraph.
	const FIGURES: Record<number, { src: string; w: number; h: number; alt: string }> = {
		4: { src: 'figures/chicken-vs-beef.png', w: 588, h: 356, alt: 'Chicken vs. beef: size of each fast-food category, with McDonald’s share' },
		10: { src: 'figures/next-costs.png', w: 1600, h: 1120, alt: 'What McDonald’s Next costs per restaurant' },
		21: { src: 'figures/revenue-profit.png', w: 999, h: 542, alt: 'McDonald’s revenue and profit, 2025 to 2027 estimates' },
		23: { src: 'figures/mcdonalds-vs-sp500.png', w: 1600, h: 920, alt: 'McDonald’s vs. the S&P 500: percent change in share price since Dec. 31, 2025' }
	};

	let active = $state(0);
	const currentPara = $derived(Math.max(0, ...EVENTS.filter((e) => e.para <= active).map((e) => e.para)));
	const events = $derived<ChartEvent[]>(
		EVENTS.filter((e) => e.para <= active && !(HIDE_AFTER[e.para] && active >= HIDE_AFTER[e.para])).map((e) => ({
			...e,
			current: e.para === currentPara
		}))
	);
	const head = $derived(idx(STEPS[active][0]));
	const view = $derived(STEPS[active][1]);

	// The paragraph being read = the last one whose top has scrolled up to just below the sticky chart.
	let chartBar: HTMLElement;
	let paras: HTMLElement[] = $state([]);
	let ticking = false;
	function update() {
		ticking = false;
		const line = chartBar.getBoundingClientRect().bottom + Math.min(48, window.innerHeight * 0.06);
		let next = 0;
		paras.forEach((el, i) => {
			if (el && el.getBoundingClientRect().top <= line) next = i + 1;
		});
		active = next;
	}
	function onScroll() {
		if (!ticking) {
			ticking = true;
			requestAnimationFrame(update);
		}
	}
	$effect(() => {
		update();
		// re-check when the page reflows (fonts, images, window size) without a scroll
		const ro = new ResizeObserver(onScroll);
		ro.observe(document.body);
		return () => ro.disconnect();
	});
</script>

<svelte:window onscroll={onScroll} onresize={onScroll} />

<header class="top">
	<div class="sprites" aria-hidden="true">
		<Sprite name="burger" size={4} />
		<Sprite name="fries" size={4} />
		<Sprite name="drumstick" size={4} />
		<Sprite name="egg" size={4} />
	</div>
</header>

<main>
	<h1 class="col">{story[0]}</h1>

	<div class="chart-bar" bind:this={chartBar}>
		<div class="chart-box">
			<TimelineChart {head} {events} {view} />
		</div>
	</div>

	<article class="col text">
		{#each story as p, i (i)}
			{#if i > 0}
				<p class:on={active === i} bind:this={paras[i - 1]}>{p}</p>
				{#if FIGURES[i]}
					<figure class="fig"><img src={FIGURES[i].src} width={FIGURES[i].w} height={FIGURES[i].h} alt={FIGURES[i].alt} loading="lazy" /></figure>
				{/if}
			{/if}
		{/each}
	</article>
</main>

<footer class="col">
	Data source: Google Finance
</footer>

<style>
	.top {
		background: var(--red);
		border-bottom: 6px solid var(--yellow);
		padding: 14px 24px;
	}
	.sprites {
		max-width: 680px;
		margin: 0 auto;
		display: flex;
		gap: 16px;
		align-items: flex-end;
	}
	.col {
		max-width: 680px;
		margin-left: auto;
		margin-right: auto;
		padding-left: 20px;
		padding-right: 20px;
	}
	h1 {
		font-size: clamp(28px, 4vw, 44px);
		line-height: 1.15;
		font-weight: 800;
		letter-spacing: -0.01em;
		margin-top: 36px;
		margin-bottom: 24px;
	}
	.chart-bar {
		position: sticky;
		top: 0;
		z-index: 2;
		padding: 8px 20px 10px;
		background: linear-gradient(var(--cream) 92%, transparent);
	}
	.chart-box {
		/* keep the chart short enough that text stays readable below it */
		width: min(100%, 900px, calc(24vh * 3.7 + 30px));
		margin: 0 auto;
	}
	.text {
		padding-top: 24px;
		padding-bottom: 50vh;
	}
	p {
		font-family: Georgia, 'Times New Roman', serif;
		font-size: 20px;
		line-height: 1.65;
		margin: 0 0 1.1em;
		padding-left: 14px;
		border-left: 5px solid transparent;
		transition: border-color 0.2s;
	}
	p.on { border-left-color: var(--yellow); }
	.fig {
		margin: 8px 0 28px;
		background: #fff;
		padding: 12px;
		border-radius: 8px;
		border: 1px solid #e2d6bb;
	}
	.fig img { display: block; width: 100%; height: auto; }
	footer {
		padding-top: 20px;
		padding-bottom: 40px;
		font-size: 14px;
		color: #6b6353;
		border-top: 2px solid #e7dcc4;
	}
	@media (max-width: 700px) {
		.top { padding: 10px 16px; }
		.chart-bar { padding: 6px 8px 8px; }
		.col { padding-left: 14px; padding-right: 14px; }
		h1 { font-size: 28px; margin-top: 24px; }
		p { font-size: 18px; padding-left: 10px; }
	}
</style>
