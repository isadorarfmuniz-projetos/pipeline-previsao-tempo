"""DAG diária do pipeline de previsão do tempo (São José dos Campos).

Cada tarefa roda um contêiner da imagem pipeline-app, a mesma que você testou
com scripts/ciclo_em_conteiner.sh.
"""
import os
from datetime import timedelta

import pendulum
from airflow.providers.docker.operators.docker import DockerOperator
from airflow.sdk import DAG
from docker.types import Mount

IMAGEM = "pipeline-app:latest"
REDE = "pipeline-previsao-tempo_default"
VOLUME_IVY = "pipeline-previsao-tempo_spark_ivy"

ENV = {
    "MINIO_ENDPOINT": "http://minio:9000",
    "MINIO_ROOT_USER": os.environ.get("MINIO_ROOT_USER", ""),
    "MINIO_ROOT_PASSWORD": os.environ.get("MINIO_ROOT_PASSWORD", ""),
    "POSTGRES_HOST": "postgres-clima",
    "POSTGRES_DB": "clima",
    "POSTGRES_USER": os.environ.get("POSTGRES_USER", "postgres"),
    "POSTGRES_PASSWORD": os.environ.get("POSTGRES_PASSWORD", ""),
    "MLFLOW_TRACKING_URI": "http://mlflow:5000",
    "HADOOP_AWS_VERSION": os.environ.get("HADOOP_AWS_VERSION", ""),
}


def tarefa(task_id, *comando):
    return DockerOperator(
        task_id=task_id,
        image=IMAGEM,
        command=list(comando),
        environment=ENV,
        network_mode=REDE,
        mounts=[Mount(source=VOLUME_IVY, target="/ivy", type="volume")],
        docker_url="unix://var/run/docker.sock",
        auto_remove="success",
        mount_tmp_dir=False,
        force_pull=False,
    )


def py(task_id, script):
    return tarefa(task_id, "python3", script)


def spark(task_id, script):
    # "bash -c" evita que o Airflow trate texto terminado em .sh como arquivo de template
    return tarefa(task_id, "bash", "-c", f"scripts/spark_submit_app.sh {script}")


with DAG(
    dag_id="previsao_tempo_diaria",
    description="Ingestão, silver/gold, validações, treino e previsão do dia",
    schedule="0 6 * * *",
    start_date=pendulum.datetime(2026, 12, 1, tz="America/Sao_Paulo"),
    catchup=False,
    max_active_runs=1,
    max_active_tasks=2,  # no máximo 2 jobs Spark ao mesmo tempo, para não sufocar a máquina
    default_args={"retries": 2, "retry_delay": timedelta(minutes=5)},
    tags=["previsao-tempo", "ml"],
) as dag:
    extrair = py("extrair_open_meteo", "src/extract/extrair_open_meteo.py")
    previous_runs = py("carga_previous_runs", "src/extract/carga_previous_runs.py")

    silver_observado = spark("silver_observado", "src/transform/bronze_para_silver_observado.py")
    validar_silver = spark("validar_silver_observado", "src/transform/validar_silver_observado.py")
    silver_previsao = spark("silver_previsao", "src/transform/bronze_para_silver_previsao.py")
    silver_baseline = spark("silver_baseline", "src/transform/bronze_para_silver_baseline.py")
    gold = spark("gold_features", "src/transform/silver_para_gold_features.py")
    validar_gold = spark("validar_gold_features", "src/transform/validar_gold_features.py")
    treinar = py("treinar_e_prever", "src/ml/treinar_e_prever.py")

    extrair >> [silver_observado, silver_previsao]
    previous_runs >> silver_baseline
    silver_observado >> validar_silver >> gold >> validar_gold
    [validar_gold, silver_previsao, silver_baseline] >> treinar
