import { useEffect, useState } from "react";

function WeatherGlyph({ condition, size = 28 }) {
  const symbols = {
    sun: <><circle cx="12" cy="12" r="4" /><path d="M12 2v2m0 16v2M4.93 4.93l1.42 1.42m11.3 11.3 1.42 1.42M2 12h2m16 0h2M4.93 19.07l1.42-1.42m11.3-11.3 1.42-1.42" /></>,
    cloud: <path d="M20 16.2a4.3 4.3 0 0 0-1.6-8.3A6.2 6.2 0 0 0 6.5 9.3 3.8 3.8 0 0 0 7 16.8h12" />,
    rain: <><path d="M20 13a4.2 4.2 0 0 0-1.6-8A6 6 0 0 0 6.5 6.2 3.7 3.7 0 0 0 7 13h13" /><path d="m9 17-1 3m6-3-1 3m6-3-1 3" /></>,
    snow: <><path d="m12 3 0 18m-7.8-13.5 15.6 9m-15.6 0 15.6-9M9 5l3 2 3-2m-6 14 3-2 3 2m-9-8 3 0 1.5-3m10.5 3-3 0-1.5 3m-10.5 0 3 0 1.5 3m10.5-3-3 0-1.5-3" /></>,
    storm: <><path d="M20 13a4.2 4.2 0 0 0-1.6-8A6 6 0 0 0 6.5 6.2 3.7 3.7 0 0 0 7 13h13" /><path d="m13 14-3 5h4l-2 4" /></>,
    fog: <><path d="M4 10h16M2 14h16m-14 4h16" /><path d="M6 6h12" /></>,
  };
  return (
    <svg aria-hidden="true" width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round">
      {symbols[condition] || symbols.cloud}
    </svg>
  );
}

function temperature(value, units) {
  const converted = units === "Imperial" ? (value * 9) / 5 + 32 : value;
  return `${Math.round(converted)}°`;
}

function windSpeed(value, units) {
  const converted = units === "Imperial" ? value / 1.609 : value;
  return `${converted.toFixed(1)} ${units === "Imperial" ? "mph" : "km/h"}`;
}

function WeatherStation({ units, weather, loading, error, location, onLocationChange, onRefresh, updatedAt }) {
  const [city, setCity] = useState(location.city || "");
  const [locationError, setLocationError] = useState("");

  useEffect(() => {
    setCity(location.city || "");
    setLocationError("");
  }, [location]);

  const searchCity = (event) => {
    event.preventDefault();
    const trimmedCity = city.trim();
    if (!trimmedCity) {
      setLocationError("Enter a city name to search.");
      return;
    }
    setLocationError("");
    onLocationChange({ city: trimmedCity });
  };

  const useCurrentLocation = () => {
    if (!navigator.geolocation) {
      setLocationError("Location access is not available in this browser.");
      return;
    }
    navigator.geolocation.getCurrentPosition(
      ({ coords }) => {
        setCity("");
        setLocationError("");
        onLocationChange({ latitude: coords.latitude, longitude: coords.longitude });
      },
      (locationRequestError) => setLocationError(`Could not get your location: ${locationRequestError.message}`),
      { enableHighAccuracy: false, timeout: 10000, maximumAge: 300000 },
    );
  };

  const visibleError = locationError || error;

  return (
    <section className="weather-page">
      <header className="weather-page-heading">
        <div>
          <span className="section-kicker">FIELD CLIMATE · LIVE</span>
          <h1>A closer look at the sky.</h1>
          <p>Weather, translated into better timing for your next field decision.</p>
        </div>
        <span className={`live-chip ${loading ? "is-loading" : ""}`}><i />{loading ? "Updating" : "Live conditions"}</span>
      </header>

      <form className="weather-search" onSubmit={searchCity}>
        <label className="weather-city-input">
          <span>Farm location</span>
          <input aria-label="Farm location" value={city} onChange={(event) => setCity(event.target.value)} placeholder="Search a city" />
        </label>
        <button className="weather-search-button" type="submit">Search forecast</button>
        <button className="weather-secondary-button" type="button" onClick={useCurrentLocation}>Use my location</button>
        <button className="weather-refresh-button" type="button" aria-label="Refresh forecast" onClick={onRefresh}>↻</button>
      </form>

      {visibleError && <div className="weather-error" role="alert"><span>{visibleError}</span><button type="button" onClick={onRefresh}>Try again</button></div>}
      {loading && !weather && <div className="weather-loading" role="status">Reading the latest conditions…</div>}

      {weather && (
        <>
          <section className="weather-feature">
            <div className="weather-feature-copy">
              <span className="weather-feature-label">RIGHT NOW · {weather.location}{weather.country ? `, ${weather.country}` : ""}</span>
              <div className="weather-condition">
                <WeatherGlyph condition={weather.current.icon} size={56} />
                <strong>{temperature(weather.current.temperature, units)}</strong>
              </div>
              <h2>{weather.current.description}</h2>
              <p>Feels like {temperature(weather.current.feels_like, units)} · {updatedAt ? `Updated ${updatedAt.toLocaleTimeString([], { hour: "numeric", minute: "2-digit" })}` : "Forecast loaded"}</p>
            </div>
            <div className="weather-feature-art" aria-hidden="true">
              <div className="weather-sun-disc" />
              <div className="weather-contour contour-one" />
              <div className="weather-contour contour-two" />
              <div className="weather-contour contour-three" />
              <span>GROW WITH THE<br />SEASON, NOT AGAINST IT.</span>
            </div>
          </section>

          <section className="weather-metrics" aria-label="Current weather details">
            <article><span>Feels like</span><strong>{temperature(weather.current.feels_like, units)}</strong><small>Perceived temperature</small></article>
            <article><span>Humidity</span><strong>{weather.current.humidity}%</strong><small>Air moisture</small></article>
            <article><span>Wind</span><strong>{windSpeed(weather.current.wind_speed, units)}</strong><small>Surface conditions</small></article>
            <article><span>Rain chance</span><strong>{weather.current.rain_probability}%</strong><small>Today · precipitation</small></article>
          </section>

          <section className="weather-forecast">
            <div className="weather-section-heading">
              <div><span className="section-kicker">THE NEXT FIVE DAYS</span><h2>Plan for what’s coming.</h2></div>
              <span>{weather.forecast.length} day outlook</span>
            </div>
            <div className="weather-forecast-grid">
              {weather.forecast.map((day, index) => (
                <article className={`weather-day ${index === 0 ? "today" : ""}`} key={day.date}>
                  <span>{new Date(`${day.date}T12:00:00`).toLocaleDateString(undefined, { weekday: "short" })}</span>
                  <WeatherGlyph condition={day.icon} size={30} />
                  <strong>{temperature(day.high, units)} <small>{temperature(day.low, units)}</small></strong>
                  <small className="weather-day-condition">{day.description}</small>
                  <small className="weather-day-rain"><WeatherGlyph condition="rain" size={14} /> {day.rain_probability}%</small>
                </article>
              ))}
            </div>
          </section>
          <footer className="weather-attribution">Forecast data by <a href="https://open-meteo.com/" target="_blank" rel="noreferrer">Open-Meteo</a> · {updatedAt?.toLocaleString()}</footer>
        </>
      )}
    </section>
  );
}

export default WeatherStation;
