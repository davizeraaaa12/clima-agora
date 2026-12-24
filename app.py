import pandas as pd
import requests
import streamlit as st


st.set_page_config(
    page_title="Clima Agora",
    layout="wide"
)


API_CIDADES = (
    "https://geocoding-api.open-meteo.com/v1/search"
)

API_CLIMA = (
    "https://api.open-meteo.com/v1/forecast"
)


@st.cache_data(ttl=3600)
def buscar_cidades(nome):
    resposta = requests.get(
        API_CIDADES,
        params={
            "name": nome,
            "count": 8,
            "language": "pt",
            "format": "json"
        },
        timeout=15
    )

    resposta.raise_for_status()

    return resposta.json().get(
        "results",
        []
    )


@st.cache_data(ttl=600)
def buscar_previsao(latitude, longitude):
    parametros = {
        "latitude": latitude,
        "longitude": longitude,
        "timezone": "auto",
        "forecast_days": 7,

        "current": (
            "temperature_2m,"
            "apparent_temperature,"
            "relative_humidity_2m,"
            "wind_speed_10m"
        ),

        "hourly": (
            "temperature_2m,"
            "precipitation_probability"
        ),

        "daily": (
            "temperature_2m_max,"
            "temperature_2m_min,"
            "precipitation_probability_max"
        )
    }

    resposta = requests.get(
        API_CLIMA,
        params=parametros,
        timeout=20
    )

    resposta.raise_for_status()

    return resposta.json()


def nome_cidade(cidade):
    partes = [
        cidade.get("name"),
        cidade.get("admin1"),
        cidade.get("country")
    ]

    return " · ".join(
        str(parte)
        for parte in partes
        if parte
    )


def mostrar_condicoes(previsao):
    atual = previsao["current"]

    coluna1, coluna2 = st.columns(2)

    coluna1.metric(
        "Temperatura",
        f"{atual['temperature_2m']} °C"
    )

    coluna2.metric(
        "Sensação térmica",
        f"{atual['apparent_temperature']} °C"
    )

    coluna3, coluna4 = st.columns(2)

    coluna3.metric(
        "Umidade",
        f"{atual['relative_humidity_2m']}%"
    )

    coluna4.metric(
        "Vento",
        f"{atual['wind_speed_10m']} km/h"
    )


def mostrar_graficos(previsao):
    horario = pd.DataFrame(
        previsao["hourly"]
    )

    horario["time"] = pd.to_datetime(
        horario["time"]
    )

    inicio = pd.to_datetime(
        previsao["current"]["time"]
    ).floor("h")

    proximas_horas = horario[
        horario["time"] >= inicio
    ].head(48)

    proximas_horas = proximas_horas.set_index(
        "time"
    )

    st.subheader("Próximas 48 horas")

    st.line_chart(
        proximas_horas[
            ["temperature_2m"]
        ].rename(
            columns={
                "temperature_2m": "Temperatura °C"
            }
        )
    )

    diaria = pd.DataFrame(
        previsao["daily"]
    )

    diaria = diaria.rename(
        columns={
            "time": "Data",
            "temperature_2m_max": "Máxima °C",
            "temperature_2m_min": "Mínima °C",
            "precipitation_probability_max": "Chuva %"
        }
    )

    st.subheader("Previsão de 7 dias")

    st.dataframe(
        diaria,
        hide_index=True,
        use_container_width=True
    )


def main():
    st.title("Clima Agora")

    st.caption(
        "Consulte condições atuais e previsões por cidade."
    )

    with st.form("buscar"):
        cidade = st.text_input(
            "Digite uma cidade",
            value="São Paulo"
        )

        procurar = st.form_submit_button(
            "Buscar"
        )

    if procurar:
        if len(cidade.strip()) < 2:
            st.warning("Digite uma cidade válida.")
        else:
            try:
                st.session_state["cidades"] = buscar_cidades(
                    cidade.strip()
                )
            except (requests.RequestException, ValueError):
                st.error("Não foi possível consultar a API.")
                st.session_state["cidades"] = []

    cidades = st.session_state.get(
        "cidades",
        []
    )

    if not cidades:
        st.info("Busque uma cidade para continuar.")
        return

    indice = st.selectbox(
        "Selecione a localização",
        range(len(cidades)),
        format_func=lambda i: nome_cidade(cidades[i])
    )

    selecionada = cidades[indice]

    try:
        previsao = buscar_previsao(
            selecionada["latitude"],
            selecionada["longitude"]
        )

        mostrar_condicoes(previsao)
        mostrar_graficos(previsao)

    except (
        requests.RequestException,
        ValueError,
        KeyError
    ):
        st.error(
            "A previsão está indisponível. Tente novamente."
        )

    st.caption(
        "Dados meteorológicos de Open-Meteo."
    )


if __name__ == "__main__":
    main()