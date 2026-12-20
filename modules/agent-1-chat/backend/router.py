import re

from .schema import tools
from .services import cities, country_views


def visual_request(message):
    s=message.casefold().strip(" .!?")
    if re.search(r"\b(?:stop|clear|end|remove) (?:the )?(?:weather )?simulation\b",s):
        return ("clear_weather_simulation", tools["clear_weather_simulation"]())
    if re.search(r"\b(?:official|alerts?|warning|forecast|live|right now|today|tomorrow|is there|will there|percent)\b|%",s):
        return None
    effects=[]
    for effect,pattern in (
        ("cyclone",r"\b(?:cyclone|hurricane|typhoon)\b"),
        ("thunderstorm",r"\b(?:thunderstorms?|lightning)\b"),
        ("rain",r"\b(?:rain|rainfall|downpour)\b"),
        ("wind",r"\b(?:wind|winds|gusts)\b"),
        ("snow",r"\b(?:snow|snowfall|blizzard)\b"),
        ("hail",r"\bhail\b"),("fog",r"\bfog\b"),
    ):
        if re.search(pattern,s):effects.append(effect)
    if not effects:return None
    explicit=re.search(r"\b(?:simulate|simulation|animate|animation|visualize|visualise|what if)\b",s)
    cyclone_shorthand=effects[0]=="cyclone" and re.match(r"^(?:show me )?(?:a )?(?:cyclone|hurricane|typhoon)\b",s)
    if not (explicit or cyclone_shorthand):return None
    place_match=re.search(r"\b(?:near|over|around|in|at)\s+(.+)$",s)
    place=place_match[1].strip() if place_match else None
    if place in ("here","this location","this area","the selected area"):place=None
    if place:
        canonical=next((n for n in (*cities,*country_views) if n.casefold()==place),None)
        place=canonical or place.title()
    return ("show_weather_simulation",tools["show_weather_simulation"](place=place,effects=effects[:4]))


def rules(message, state):
    s = message.casefold()
    out = []

    def add(name, **args):
        out.append(
            (name, tools[name].model_validate_json(__import__("json").dumps(args)))
        )

    def has(pattern):
        return re.search(pattern, s)

    where = next(
        (name for name in cities if re.search(r"\b" + name.casefold() + r"\b", s)), None
    )
    for word, name in [
        ("ગુજરાત", "Gujarat"),
        ("गुजरात", "Gujarat"),
        ("भारत", "India"),
        ("ભારત", "India"),
        ("અમદાવાદ", "Ahmedabad"),
        ("अहमदाबाद", "Ahmedabad"),
        ("સુરત", "Surat"),
    ]:
        if word in s:
            where = name
    if not where:
        destination = re.search(r"(?:zoom (?:to|into)|fly to)\s+(.+?)\s*[.?!]*$", s)
        if destination:
            where = next(
                (country for country in country_views if country.casefold() == destination[1]),
                None,
            )
    if not where:
        m = re.search(
            r"\b(?:in|for|zoom (?:to|into)) ([a-z]+)(?:[?.!]| tomorrow| today|$)", s
        )
        if m and m[1] not in ("here", "hindi", "gujarati", "english", "me"):
            where = m[1].title()
    a = {"place": where} if where else {}
    if has(
        "glossary|terminology|definition|what is a |bulletin|guideline|advisory|knowledge base"
    ):
        add("search_knowledge_base", query=message[:300])
        return out
    if where or has("zoom|fly to"):
        add("zoom_to_location", **a)
    day = has(r"\b\d{4}-\d{2}-\d{2}\b")
    future = has(r"(\d+) days?")
    tomorrow = has("tomorrow|कल|આવતીકાલ|આવતી કાલ")
    f = {**a, "horizon_days": int(future[1]) if future else int(bool(tomorrow))}
    if day:
        f["day"] = day[0]
    if has("reset"):
        add("reset_globe")
    elif has("pause|play timeline"):
        add(
            "set_timeline", action="pause_timeline" if "pause" in s else "play_timeline"
        )
    elif has("what if|increase|decrease|scenario|વધે|बढ़"):
        pct = has(r"([+-]?\d+(?:\.\d+)?)\s*%")
        if pct:
            add(
                "simulate_weather_scenario",
                percent=float(pct[1]) * (-1 if "decrease" in s else 1),
            )
    elif has("warehouse|asset|storage yard|protect first|one crew|गोदाम|ગોદામ|વખાર|exposure"):
        add("calculate_asset_exposure")
    elif has("warning|alert|चेतावनी|ચેતવણી"):
        add("get_official_alerts", **a)
    elif has("uncertainty|confidence|अनिश्चित|અનિશ્ચિત"):
        add("get_forecast_uncertainty", **f)
    elif has("compar|correct|why|तुलना|સરખા|તફાવત|સુધાર"):
        add("compare_forecasts", **f)
        add("compare_globe_views")
    elif has("monsoon|regime|मानसून|ચોમાસ"):
        add("get_monsoon_regime", **f)
        add("set_globe_layer", layer="monsoon_regime")
    elif has("histor|replay") or day:
        add("get_historical_weather", **f)
    elif tomorrow or future or has("rain|forecast|बारिश|वर्षा|વરસાદ"):
        add("get_rainfall_forecast", **f)
    elif has("weather|temperature|wind|humidity|pressure|cloud|मौसम|હવામાન|તાપમાન"):
        add("get_weather", **a)
    elif not out:
        add("search_knowledge_base", query=message[:300])
    for key in [
        "rainfall_probability",
        "wind",
        "temperature",
        "humidity",
        "pressure",
        "clouds",
        "rainfall",
    ]:
        if key.replace("_", " ") in s and has("layer|map|show") and not has("compar"):
            add("set_globe_layer", layer=key)
            break
    return out
