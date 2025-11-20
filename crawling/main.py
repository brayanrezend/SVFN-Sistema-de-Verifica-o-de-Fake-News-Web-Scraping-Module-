import json
import mysql.connector
from datetime import datetime
import pytz
import os

from scrapy.crawler import CrawlerProcess
from scrapy.utils.project import get_project_settings

from noticias import NoticiasSpider


def main():
    # get config
    config_path = os.environ.get("SVFN_CONFIG_PATH", "/app/config.json")
    config = json.load(open(config_path, encoding="utf-8"))

    connection = mysql.connector.connect(**config["db"])

    settings = get_project_settings()
    process = CrawlerProcess(settings)

    cur = connection.cursor(buffered=True)

    tz = pytz.timezone("America/Sao_Paulo")
    dt_now = str(datetime.now(tz)).split(".")[0]
    cur.execute(
        """INSERT INTO adm_crawlers_analytics (robo, data_hora_inicio) VALUES (%s, %s)""",
        ("news", dt_now),
    )
    connection.commit()

    total_spiders = 31

    # BUSCA CONFIG + TIPO DA ORGANIZAÇÃO
    cur.execute(
        """
        SELECT
          oc.id_organizacao,
          oc.url_lista_noticias,
          oc.titulo,
          oc.imagem,
          oc.conteudo,
          oc.url_noticia,
          oc.url_proxima,
          oc.data,
          o.nome,
          o.url_site,
          o.id_tipo
        FROM organizacoes_configuracoes_noticias oc
        JOIN organizacoes o ON oc.id_organizacao = o.id
        WHERE oc.ativo = 1
        """
    )
    results = cur.fetchall()

    for result in results:
        print("ORGANIZACAO:", result[8])
        process.crawl(
            NoticiasSpider,
            {
                "id": result[0],
                "url_lista_noticias": result[1],
                "titulo": result[2],
                "imagem": result[3],
                "conteudo": result[4],
                "url_noticia": result[5],
                "url_proxima": result[6],
                "data": result[7],
                "organizacao_nome": result[8],
                "url_site": result[9],
                "id_tipo": result[10],  
                "done_to_exit": 10,
            },
            connection,
            total_spiders,
        )

    process.start()


if __name__ == "__main__":
    main()
