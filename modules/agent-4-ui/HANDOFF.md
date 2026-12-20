# Agent 4 UI: handoff (final slice)

## Verification status
- `npm install`, `tsc --noEmit` and `next build` succeeded (Next 15.5, React 19). `/` and `/showcase` returned HTTP 200 from `next start`.
- NOT verified: nothing was viewed in a browser. No visual check, mobile layout check, keyboard walkthrough, reduced-motion check or View Transitions check has happened. Treat layout and animation behaviour as untested.

## Run
```
npm install
npm run dev        # http://localhost:3000  (/ = app, /showcase = 16 interactions)
npm run build && npm start
```
Dependencies: next, react, react-dom (+ typescript, @types/*). No animation or icon libraries; icons are inline SVG (`components/Icons.tsx`). Instrument Sans is NOT loaded (system fallback via tokens.css); add `next/font` in `app/layout.tsx` if wanted (needs network at build).

## Mounting real modules
`<AppShell slots={{ Earth, Chat, Weather, Risk, Timeline }} {...callbacks} />`. Slot prop types live in `contracts/types.ts`:
- `Earth`: `EarthSlotProps` (theme, location, layers in draw order, forecastMode, timeISO, `command: GlobeCommand | null`). Feed `command` to the Cesium module; `fly_to` follows the 1.0 `globe.command` structure (`makeFlyTo`, `isFlyTo` helpers).
- `Chat`: `ChatSlotProps` (open, onOpenChange, location, `onGlobeCommand`). Call `onGlobeCommand(cmd)` with backend commands; a `fly_to` also updates the selected location.
- `Weather`: `WeatherSlotProps`; `Risk`: `RiskSlotProps` (open/collapse, rainAdjustPct, optional `onRunScenario` promise drives the progress button); `Timeline`: `TimelineSlotProps` (ISO dates).
- Shell props: `weather`, `risk`, `weatherLoading`, `dataSource` (openweather | open-meteo | fixture), `operatingMode` (live | fallback | demo), plus `onLocationSelect`, `onLayersChange`, `onForecastModeChange`, `onTimelineChange`, `onThemeChange`, `onGlobeCommand`, `onRiskVisibilityChange`, `onRainAdjustChange`, `onRunScenario`.
- Backend prefixes (/api/v1/chat, /weather, /risk) are not called; the UI makes no network requests.
Default slot components are placeholders. All data comes from `fixtures/demo.ts` and is labelled as demo fixtures.

## Interactions (`interactions/`, exported from `index.ts`)
1 ToggleSquash (layer popover), 2 HoldToConfirm (clear saved; keyup bug fixed, only Enter/Space), 3 MagneticButton (chat send, "Ask about this place"; mouse only), 4 TapPillGlide (raw vs AI-corrected), 5 SkeletonHandoff (weather, risk), 6 ButtonToProgress (Run scenario; demo progress when no `onRunScenario`), 7 OriginAwarePopover (Layers, Saved), 8 SearchExpand (mock places), 9 VelocityTilt (weather panel), 10 LiquidHeart (`useId` clip-path id), 11 darkModeWipe, 12 NumberOdometer, 13 TextDecoder (wordmark), 14 DragLift (layer order, arrow keys on handle), 15 CarouselDepth (daily forecast), 16 DeleteCollapse (saved locations).
All 16 are written and compile. 1, 2, 4, 10, 11, 12 were rebuilt from the earlier handoff notes because the original component files were not provided. None has been exercised in a browser.

## Not done / limitations
- Real Earth, chatbot, weather and risk logic; tests; screenshots; accessibility audit.
- Mobile: chat and risk are bottom sheets (one at a time); the weather panel collapses behind a "Details" button. Unchecked on real devices.
- Risk bars use a 4x display scale; the adjustment slider does not change fixture values.
- HoldToConfirm's hint element id is not unique if several are on one page.

## Checklist
[x] tokens preserved [x] AppShell + slots [x] 16 interactions [x] weather/risk panels [x] timeline [x] showcase [x] build [ ] browser verification [ ] integration
