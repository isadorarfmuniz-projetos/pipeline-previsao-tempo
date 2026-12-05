from unittest.mock import MagicMock, patch

import pytest
import requests

import extrair_open_meteo as ex


def resposta_fake(json_data=None, erro=None):
    resp = MagicMock()
    resp.json.return_value = json_data
    if erro:
        resp.raise_for_status.side_effect = erro
    return resp


def com_sessao(resposta):
    sessao = MagicMock()
    sessao.get.return_value = resposta
    return patch.object(ex, "sessao_http", return_value=sessao)


def test_erro_http_propaga():
    with com_sessao(resposta_fake(erro=requests.HTTPError("500"))):
        with pytest.raises(requests.HTTPError):
            ex.buscar_forecast()


def test_resposta_vazia_levanta_erro():
    with com_sessao(resposta_fake(json_data={})):
        with pytest.raises(ValueError):
            ex.buscar_forecast()


def test_resposta_sem_datas_levanta_erro():
    with com_sessao(resposta_fake(json_data={"daily": {"time": []}})):
        with pytest.raises(ValueError):
            ex.buscar_forecast()


def test_resposta_valida_e_retornada():
    dados = {"daily": {"time": ["2026-12-05"], "temperature_2m_max": [30.0]}}
    with com_sessao(resposta_fake(json_data=dados)):
        assert ex.buscar_forecast() == dados
