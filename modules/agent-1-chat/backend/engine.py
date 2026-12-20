import asyncio
import json
import math
import os
import re
import time
from uuid import uuid4

import httpx
from pydantic import TypeAdapter

from .knowledge import search
from .providers import config, plan
from .router import rules, visual_request
from .schema import Answer, Command, Location, tools
from .services import MockRisk, MockWeather, Risk, Weather, country_views, locate, paths

sessions = {}
command = TypeAdapter(Command)


def event(kind, data):
    return {"event": kind, "data": data}


def number(v):
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
        raise ValueError("numeric")
    return round(v, 2)


def describe(tool, r, L):
    if "alerts" in r:
        alerts = r["alerts"]
        if not alerts:
            return (
                L(
                    "No matching nowcast. Check IMD directly.",
                    "मिलता हुआ नाउकास्ट नहीं मिला। IMD देखें।",
                    "મેળ ખાતી સૂચના મળી નથી. IMD તપાસો.",
                ),
                {},
                None,
            )
        a = alerts[0]
        return (
            f"IMD · {a['region']} · {a['description'][:500]} · {a['valid_from']} — {a['valid_to']}",
            {},
            a["published"],
        )
    if "raw" in r:
        values = {
            "GFS": number(r["raw"]),
            "RF": number(r["corrected"]),
            "Satellite": number(r["observed"]),
        }
        raw, rf, obs = values.values()
        text = L(
            f"24 h replay · GFS **{raw} mm**, experimental correction **{rf} mm**, satellite estimate **{obs} mm**.",
            f"24 घंटे का ऐतिहासिक पूर्वानुमान · GFS {raw} mm, प्रयोगात्मक सुधार {rf} mm, उपग्रह अनुमान {obs} mm।",
            f"૨૪ કલાકનું ઐતિહાસિક પૂર્વાનુમાન · GFS {raw} mm, પ્રાયોગિક સુધારો {rf} mm, ઉપગ્રહ અંદાજ {obs} mm.",
        )
        if tool in (
            "compare_forecasts",
            "get_corrected_forecast",
            "get_monsoon_regime",
            "get_forecast_uncertainty",
        ):
            wet = number(r["wet_fraction"] * 100)
            text += " " + L(
                f"The forest uses location and regional rain patterns. {wet}% of sampled points were forecast wet. It missed every heavy event in testing. Its interval is unreliable.",
                f"मॉडल में स्थान और क्षेत्रीय वर्षा शामिल हैं। {wet}% बिंदुओं पर वर्षा का अनुमान था। परीक्षण में सभी भारी वर्षा घटनाएँ छूट गईं। अंतराल अविश्वसनीय है।",
                f"મોડેલ સ્થળ અને પ્રાદેશિક વરસાદનો ઉપયોગ કરે છે. {wet}% બિંદુઓ પર વરસાદનો અંદાજ હતો. પરીક્ષણમાં ભારે વરસાદની બધી ઘટનાઓ ચૂકી ગઈ. અંતરાલ વિશ્વસનીય નથી.",
            )
            if r.get("analog_residual_mm") is not None:
                bias = number(r["analog_residual_mm"])
                text += " " + L(
                    f"Similar training cases averaged {bias:+} mm relative to GFS. This is an association.",
                    f"समान प्रशिक्षण मामलों का औसत अंतर {bias:+} mm था।",
                    f"સમાન તાલીમ કિસ્સાઓનો સરેરાશ તફાવત {bias:+} mm હતો.",
                )
            if tool == "get_monsoon_regime":
                text += " " + r["regime"].split("|")[0]
            if tool == "get_forecast_uncertainty":
                text += f" RF · {number(r['lower'])}–{number(r['upper'])} mm."
        return text, values, r["valid_at"]
    fields = [
        ("temp", "°C", L("Temperature", "तापमान", "તાપમાન")),
        ("rain", "mm", L("Rain", "बारिश", "વરસાદ")),
        ("wind", "m/s", L("Wind", "हवा", "પવન")),
        ("humidity", "%", L("Humidity", "आर्द्रता", "ભેજ")),
        ("pressure", "hPa", L("Pressure", "दबाव", "દબાણ")),
    ]
    parts = [
        f"{label} {number(r[k])} {unit}"
        for k, unit, label in fields
        if r.get(k) is not None
    ]
    if r.get("rain") is not None:
        parts.append(f"Δt {number(r['period_h'])} h")
    else:
        parts.append(L("Rain unknown", "वर्षा अज्ञात", "વરસાદ અજ્ઞાત"))
    return " · ".join(parts), {}, r["valid_at"]


def consolidate(calls, p, state):
    candidates = {
        "get_rainfall_forecast",
        "get_corrected_forecast",
        "compare_forecasts",
    }

    def key(arg):
        point = arg.point or (p if not arg.place else None)
        where = (
            (point.latitude, point.longitude)
            if arg.point
            else (arg.place or (p.name if p else "")).casefold()
        )
        return where, str(arg.day or state.get("day")), arg.horizon_days

    groups = {}
    for name, arg in calls:
        if name in candidates:
            groups.setdefault(key(arg), set()).add(name)
    out = []
    seen = set()
    for name, arg in calls:
        if name in candidates:
            signature = key(arg)
            if signature in seen:
                continue
            seen.add(signature)
            if len(groups[signature]) > 1:
                name = "compare_forecasts"
        out.append((name, arg))
    return out


async def events(req):
    now = time.monotonic()
    for k in list(sessions):
        if now - sessions[k]["updated"] > 1800:
            sessions.pop(k, None)
    cid = req.conversation_id or uuid4()
    state = sessions.get(cid, {}).copy()
    msg = req.message
    lang = req.language
    for pattern, code in [
        ("gujarati|ગુજરાતીમાં", "gu"),
        ("hindi|हिंदी में", "hi"),
        ("english", "en"),
    ]:
        if re.search(pattern, msg, re.I):
            lang = code
    if req.language == "en" and not re.search("english", msg, re.I):
        if re.search("[\u0a80-\u0aff]", msg):
            lang = "gu"
        elif re.search("[\u0900-\u097f]", msg):
            lang = "hi"

    def L(en, hi, gu):
        return {"en": en, "hi": hi, "gu": gu}[lang]

    p = state.get("location")
    if req.globe:
        if req.globe.selected_location:
            p = req.globe.selected_location
        elif req.globe.selected_region:
            try:
                p = await locate(req.globe.selected_region, req.demo)
            except (ValueError, httpx.HTTPError, KeyError, TypeError):
                p = None
        if req.globe.time:
            state["day"] = str(req.globe.time)
    repeat = state.get("last") and re.search(
        r"(explain|translate|results|बताओ|સમજાવો).*(gujarati|hindi|english|ગુજરાતી|हिंदी)|^(ગુજરાતીમાં|हिंदी में)",
        msg,
        re.I,
    )
    provider = "deterministic-demo"
    calls = []
    try:
        visual=visual_request(msg)
    except ValueError:
        visual=None
    if visual:
        provider="fast"
        calls=[visual]
    elif repeat:
        name, args = state["last"]
        calls = [(name, tools[name].model_validate_json(args))]
        provider = "context-replay"
    else:
        if not req.demo and req.provider != "fast":
            selected = None if req.provider == "auto" else [p for p in config() if p.name == req.provider]
            context = dict(
                    location=p.name if p else None,
                    last=state.get("recent", []),
                    day=state.get("day"),
                    layers=req.globe.active_layers if req.globe else [],
            )
            try:
                async with asyncio.timeout(12 if req.provider == "auto" else 8):
                    provider, calls = await plan(msg, context, providers=selected)
            except TimeoutError:
                calls = []
        if not req.demo and not calls:
            provider = "fast" if req.provider == "fast" else "fast-fallback"
        if not calls:
            try:
                calls = rules(msg, state)
            except ValueError:
                calls = []
        else:
            # Preserve explicit compound requests when the planner omits a clause.
            direct = []
            try:
                direct = rules(msg, state)
            except ValueError:
                direct = []
            names = {name for name, _ in calls}
            essential = {"zoom_to_location", "get_weather", "calculate_asset_exposure", "simulate_weather_scenario"}
            missing = [(name, arg) for name, arg in direct if name in essential and name not in names]
            if missing:
                calls = [(name,arg) for name,arg in calls if name != "search_knowledge_base"] + missing
    calls = consolidate(calls, p, state)
    texts = []
    citations = []
    commands = []
    cards = []

    def globe(action, payload):
        cmd = command.validate_json(
            json.dumps(
                dict(
                    version="1.0",
                    type="globe.command",
                    request_id=str(uuid4()),
                    action=action,
                    payload=payload,
                )
            )
        ).model_dump(mode="json")
        commands.append(cmd)
        return event("globe.command", cmd)

    for name, arg in calls:
        yield event("tool.started", {"name": name})
        args = arg.model_dump(mode="json", exclude_none=True)
        ok = True
        try:
            if args.get("point"):
                p = Location(name="Map pin", **args["point"])
            elif args.get("place"):
                p = None
                p = await locate(args["place"], req.demo, worldwide=name=="show_weather_simulation")
            if name=="show_weather_simulation":
                if not p:raise ValueError("Select a location for the simulation")
                yield globe("show_weather_simulation",dict(**p.model_dump(),effects=args["effects"]))
                effects=", ".join(args["effects"])
                texts.append(L(
                    f"Illustrative simulation near {p.name}: {effects}. This animation does not represent a real event or forecast. Use Stop on the globe to dismiss it.",
                    f"{p.name} के पास मौसम का उदाहरण: {effects}। यह वास्तविक घटना या पूर्वानुमान नहीं है।",
                    f"{p.name} નજીક હવામાનનું દૃશ્ય: {effects}। આ વાસ્તવિક ઘટના કે આગાહી નથી.",
                ))
                yield event("tool.completed", {"name": name, "ok": True})
                continue
            if name=="clear_weather_simulation":
                yield globe("clear_weather_simulation",{})
                texts.append(L("Simulation cleared.","सिमुलेशन बंद।","સિમ્યુલેશન બંધ."))
                yield event("tool.completed", {"name": name, "ok": True})
                continue
            if name == "zoom_to_location":
                if not p:
                    raise ValueError()
                yield globe(
                    "fly_to",
                    dict(
                        latitude=p.latitude,
                        longitude=p.longitude,
                        altitude_m={"India": 6500000, "Gujarat": 1300000}.get(
                            p.name, country_views.get(p.name, (0, 0, 500000))[2]
                        ),
                    ),
                )
                texts.append(L("Map focus", "मानचित्र", "નકશો") + " · " + p.name)
            elif name in paths:
                if not p:
                    raise ValueError()
                day = args.get("day") or state.get("day")
                horizon = args.get("horizon_days", 0)
                if horizon:
                    day = None
                svc = (
                    MockWeather()
                    if req.demo or not os.getenv("WEATHER_URL")
                    else Weather()
                )
                if p.name == "India" and name == "get_monsoon_regime":
                    texts.append(
                        L(
                            "I can request the India view. My replay covers Gujarat only, so I cannot identify a national active or break phase.",
                            "केवल गुजरात का नमूना है। राष्ट्रीय मानसून चरण अज्ञात है।",
                            "માત્ર ગુજરાતનો નમૂનો છે. રાષ્ટ્રીય ચોમાસાનો તબક્કો અજ્ઞાત છે.",
                        )
                    )
                    ok = False
                    yield event("tool.completed", dict(name=name, ok=ok))
                    continue
                source, mode, r = await svc.fetch(name, p, day, horizon)
                text, values, valid = describe(name, r, L)
                if mode in ("demo", "historical") and horizon:
                    raise ValueError()
                label = p.name
                if "raw" in r:
                    label += f" · {number(r['lat'])}° N {number(r['lon'])}° E"
                    state["day"] = r["issued_at"][:10]
                    yield globe("set_time", {"day": state["day"]})
                texts.append(f"**{label}** · {mode}\n\n{text}")
                cards.append(
                    dict(
                        label=label, mode=mode, values=values, unit="mm", valid_at=valid
                    )
                )
                citations.append(
                    dict(
                        title=source,
                        valid_at=valid,
                        issued_at=r.get("issued_at"),
                        url="https://mausam.imd.gov.in/" if "alerts" in r else None,
                    )
                )
            elif name in (
                "simulate_weather_scenario",
                "calculate_asset_exposure",
                "analyze_route_exposure",
            ):
                if not p:
                    raise ValueError()
                if "percent" in args and not repeat:
                    matches = re.findall(r"([+-]?\d+(?:\.\d+)?)\s*%", msg)
                    if (
                        not matches
                        or float(matches[0]) * (-1 if "decrease" in msg.lower() else 1)
                        != args["percent"]
                    ):
                        raise ValueError()
                svc = MockRisk() if req.demo or not os.getenv("RISK_URL") else Risk()
                if isinstance(svc, MockRisk) and state.get("day") not in (
                    None,
                    "2024-08-26",
                ):
                    raise ValueError()
                if isinstance(svc, MockRisk) and p.name not in (
                    "Gujarat",
                    "Ahmedabad",
                    "Rajkot",
                    "Surat",
                    "Vadodara",
                ):
                    raise ValueError()
                d = await svc.fetch(name, args, p)
                values = {k: number(v) for k, v in d["values"].items()}
                hits = ", ".join(d["exposed"]) or "—"
                value = number(d["inr"])
                intro = (
                    L(
                        "Synthetic Gujarat portfolio",
                        "काल्पनिक गुजरात पोर्टफोलियो",
                        "ગુજરાતનો કાલ્પનિક પોર્ટફોલિયો",
                    )
                    if isinstance(svc, MockRisk)
                    else d["source"]
                )
                change = args.get("percent", 0)
                text = L(
                    f"Rain change {change:+g}%. Exposed at ≥64.5 mm/day · {hits}.",
                    f"वर्षा बदलाव {change:+g}%। ≥64.5 mm/दिन पर प्रभावित · {hits}।",
                    f"વરસાદમાં ફેરફાર {change:+g}%. ≥64.5 mm/દિવસ પર અસરગ્રસ્ત · {hits}.",
                )
                if "points" not in args:
                    text += " " + L(
                        f"Exposed value ₹{value:,}. Loss unknown.",
                        f"जोखिम में ₹{value:,}। हानि अज्ञात।",
                        f"જોખમમાં ₹{value:,}. નુકસાન અજ્ઞાત.",
                    )
                if d.get("unit") == "INR":
                    first = d.get("first") or "—"
                    text = L(
                        f"Synthetic forecast, rainfall adjustment {change:+g}%. Exposed value ₹{value:,}. First priority for one crew: {first}.",
                        f"काल्पनिक पूर्वानुमान, वर्षा बदलाव {change:+g}%। जोखिम में ₹{value:,}। पहली प्राथमिकता: {first}।",
                        f"કાલ્પનિક આગાહી, વરસાદમાં ફેરફાર {change:+g}%. જોખમમાં ₹{value:,}. પ્રથમ પ્રાથમિકતા: {first}.",
                    )
                if d.get("route_checked"):
                    text = L("Agent 5 evaluated the route with synthetic rainfall. This is a scenario check.","मार्ग का काल्पनिक वर्षा से परीक्षण हुआ।","કાલ્પનિક વરસાદથી માર્ગનું મૂલ્યાંકન થયું.")
                texts.append(f"**{intro}** · {d['mode']}\n\n{text}")
                cards.append(
                    dict(
                        label=intro,
                        mode=d["mode"],
                        values=values,
                        unit=d.get("unit","mm"),
                        valid_at=d["valid_at"],
                    )
                )
                citations.append(dict(title=d["source"], valid_at=d["valid_at"]))
                yield globe(
                    "set_layer", dict(layer="scenario" if change else "asset_exposure")
                )
            elif name == "search_knowledge_base":
                hits = await asyncio.to_thread(search, arg.query)
                citations.extend(hits)
                texts.append(
                    L(
                        "Matching excerpts are in Sources. Treat them as unverified references.",
                        "स्रोतों में अप्रमाणित अंश देखें।",
                        "સ્રોતોમાં અચકાસેલા અંશો જુઓ.",
                    )
                    if hits
                    else L(
                        "No matching reference. Try a location and a weather question.",
                        "स्रोत नहीं मिला। स्थान और मौसम पूछें।",
                        "સ્રોત મળ્યો નથી. સ્થળ અને હવામાન વિશે પૂછો.",
                    )
                )
            else:
                action = {
                    "set_globe_layer": "set_layer",
                    "compare_globe_views": "compare_views",
                    "reset_globe": "reset_view",
                }.get(name, name)
                if name == "set_timeline":
                    action = args.pop("action")
                    if "day" in args:
                        state["day"] = args["day"]
                if name == "reset_globe":
                    p = None
                    state.clear()
                if name == "highlight_region":
                    p = await locate(arg.region, req.demo)
                yield globe(action, args)
            if name in paths or name in (
                "simulate_weather_scenario",
                "calculate_asset_exposure",
                "analyze_route_exposure",
            ):
                state["last"] = (name, arg.model_dump_json())
        except (
            ValueError,
            KeyError,
            IndexError,
            TypeError,
            AttributeError,
            httpx.HTTPError,
        ):
            ok = False
            texts.append(
                L(
                    "No verified result for that place or time. The offline replay covers Gujarat on 26 Aug 2024.",
                    "इस स्थान या समय का सत्यापित परिणाम उपलब्ध नहीं है। ऑफलाइन डेटा गुजरात, 26 अगस्त 2024 का है।",
                    "આ સ્થળ અથવા સમય માટે ચકાસેલું પરિણામ નથી. ઑફલાઇન માહિતી ગુજરાત, 26 ઑગસ્ટ 2024 માટે છે.",
                )
            )
        yield event("tool.completed", dict(name=name, ok=ok))
    if not calls:
        texts.append(
            L(
                "Please specify a valid date, horizon or percentage.",
                "मान्य तारीख, अवधि या प्रतिशत बताएं।",
                "માન્ય તારીખ, સમયગાળો અથવા ટકાવારી જણાવો.",
            )
        )
    if not texts:
        texts.append(
            L("Map command ready.", "मानचित्र आदेश तैयार है।", "નકશાનો આદેશ તૈયાર છે.")
        )
    for ref in citations:
        yield event("citation", ref)
    text = "\n\n".join(texts)
    if provider == "fast-fallback":
        text = L(
            "Model unavailable or slow. Fast mode handled this request.",
            "मॉडल उपलब्ध नहीं था या धीमा था। तेज़ मोड का उपयोग किया गया।",
            "મોડેલ ઉપલબ્ધ ન હતું અથવા ધીમું હતું. ઝડપી મોડ વપરાયો.",
        ) + "\n\n" + text
    if provider == "deterministic-demo":
        text = (
            "**"
            + L("Deterministic demo", "नियम आधारित डेमो", "નિયમ આધારિત ડેમો")
            + "**\n\n"
            + text
        )
    for chunk in re.findall(r"\S+\s*", text):
        yield event("message.delta", {"text": chunk})
    nexts = [
        "Show me the monsoon situation across India",
        "Zoom into Gujarat",
        "Compare raw and AI-corrected rainfall forecasts",
        "Why is the corrected forecast different?",
        "Which of my warehouses are exposed to heavy rainfall?",
        "What if rainfall increases by 30%?",
        "Explain the results in Gujarati",
    ]
    idx = next(
        (
            i
            for i, x in enumerate(nexts)
            if x.casefold() == msg.strip().rstrip(".").casefold()
        ),
        -1,
    )
    answer = Answer(
        conversation_id=cid,
        provider=provider,
        text=text,
        commands=commands,
        citations=citations,
        cards=cards,
        tools=[k for k, _ in calls],
        language=lang,
        followups=[nexts[(idx + 1) % 7], "Show rainfall map", "Forecast uncertainty"],
    )
    state.update(
        location=p,
        updated=time.monotonic(),
        recent=(state.get("recent", []) + answer.tools)[-6:],
    )
    if len(sessions) >= 512:
        sessions.pop(next(iter(sessions)))
    sessions[cid] = state
    yield event("done", answer.model_dump(mode="json"))
