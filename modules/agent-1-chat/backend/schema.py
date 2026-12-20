from datetime import date
from typing import Annotated, Literal, Union
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, create_model, model_validator


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)


Name = Annotated[
    str, Field(min_length=1, max_length=70, pattern=r"^[\w\s.,'\-\u0900-\u0aff]+$")
]
Layer = Literal[
    "rainfall",
    "rainfall_probability",
    "corrected_rainfall",
    "wind",
    "temperature",
    "humidity",
    "pressure",
    "clouds",
    "monsoon_regime",
    "forecast_uncertainty",
    "asset_exposure",
    "scenario",
]


class Point(Strict):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


class Location(Point):
    name: Name


class Fly(Point):
    altitude_m: int = Field(default=500000, ge=100, le=30000000)


class Region(Strict):
    region: Name


class Layers(Strict):
    layer: Layer


class Time(Strict):
    day: date = Field(strict=False)


class Compare(Strict):
    left: Layer = "rainfall"
    right: Layer = "corrected_rainfall"


class Markers(Strict):
    markers: list[Location] = Field(min_length=1, max_length=30)

WeatherEffect = Literal["cyclone", "rain", "wind", "snow", "thunderstorm", "hail", "fog"]


class WeatherSimulation(Location):
    effects: list[WeatherEffect] = Field(min_length=1, max_length=4)


actions = dict(
    fly_to=Fly,
    set_layer=Layers,
    set_time=Time,
    play_timeline=Strict,
    pause_timeline=Strict,
    highlight_region=Region,
    add_markers=Markers,
    clear_markers=Strict,
    compare_views=Compare,
    reset_view=Strict,
    show_weather_simulation=WeatherSimulation,
    clear_weather_simulation=Strict,
)


class Header(Strict):
    version: Literal["1.0"]
    type: Literal["globe.command"]
    request_id: UUID = Field(strict=False)


Command = Annotated[
    Union[
        tuple(
            create_model(k, __base__=Header, action=(Literal[k], ...), payload=(v, ...))
            for k, v in actions.items()
        )
    ],
    Field(discriminator="action"),
]


class Globe(Strict):
    selected_location: Location | None = None
    selected_region: Name | None = None
    active_layers: list[Layer] = Field(default_factory=list, max_length=12)
    time: date | None = Field(default=None, strict=False)


class Chat(Strict):
    provider: Literal["auto", "fast", "groq", "gemini", "ollama", "nim"] = "auto"
    message: str = Field(min_length=1, max_length=1600, pattern=r"\S")
    language: Literal["en", "hi", "gu"] = "en"
    conversation_id: UUID | None = Field(default=None, strict=False)
    globe: Globe | None = None
    demo: bool = False


class Place(Strict):
    place: Name | None = None
    point: Point | None = None

    @model_validator(mode="after")
    def exclusive(self):
        if self.place and self.point:
            raise ValueError("one location only")
        return self


class Forecast(Place):
    day: date | None = None
    horizon_days: int = Field(default=0, ge=0, le=5)


class Scenario(Strict):
    percent: float = Field(ge=-100, le=300)


class VisualScenario(Place):
    effects: list[WeatherEffect] = Field(min_length=1, max_length=4)


class Search(Strict):
    query: str = Field(min_length=1, max_length=300)


class Timeline(Strict):
    action: Literal["set_time", "play_timeline", "pause_timeline"] = "set_time"
    day: date | None = None

    @model_validator(mode="after")
    def check(self):
        if (self.action == "set_time") != (self.day is not None):
            raise ValueError("wrong timeline payload")
        return self


class Route(Strict):
    points: list[Point] = Field(min_length=2, max_length=20)


tools = dict(
    get_weather=Place,
    get_rainfall_forecast=Forecast,
    get_corrected_forecast=Forecast,
    get_monsoon_regime=Forecast,
    get_official_alerts=Place,
    get_historical_weather=Forecast,
    compare_forecasts=Forecast,
    get_forecast_uncertainty=Forecast,
    calculate_asset_exposure=Strict,
    simulate_weather_scenario=Scenario,
    show_weather_simulation=VisualScenario,
    clear_weather_simulation=Strict,
    analyze_selected_region=Forecast,
    analyze_route_exposure=Route,
    search_knowledge_base=Search,
    zoom_to_location=Place,
    set_globe_layer=Layers,
    set_timeline=Timeline,
    highlight_region=Region,
    compare_globe_views=Compare,
    reset_globe=Strict,
    add_markers=Markers,
    clear_markers=Strict,
)


def function(name, cls):
    schema = cls.model_json_schema()
    defs = schema.pop("$defs", {})

    def clean(obj):
        if isinstance(obj, list):
            return [clean(x) for x in obj]
        if not isinstance(obj, dict):
            return obj
        if "$ref" in obj:
            return clean(defs[obj["$ref"].split("/")[-1]])
        return {k: clean(v) for k, v in obj.items() if k not in ("title", "default")}

    return dict(
        type="function",
        function=dict(
            name=name, description=name.replace("_", " "), parameters=clean(schema)
        ),
    )


functions = [function(k, v) for k, v in tools.items()]


class Answer(Strict):
    conversation_id: UUID = Field(strict=False)
    provider: str
    text: str
    language: str
    commands: list[Command]
    citations: list[dict]
    cards: list[dict]
    followups: list[str]
    tools: list[str]
