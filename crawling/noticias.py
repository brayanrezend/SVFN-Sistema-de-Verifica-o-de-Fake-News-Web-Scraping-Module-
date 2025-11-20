import scrapy
import bleach
from datetime import datetime
import requests
import os
import re


class NoticiasSpider(scrapy.Spider):
    name = "noticia"

    custom_settings = {
        "USER_AGENT": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/92.0.4515.131 Safari/537.36",
        "ROBOTSTXT_OBEY": "False",
    }

    def text_clean(self, txt):
        txt = re.sub(u"[^a-zA-Z0-9áéíóúÁÉÍÓÚâêîôÂÊÎÔãõÃÕçÇ: ]", "", txt)
        comAcentos = "ÄÅÁÂÀÃäáâàãÉÊËÈéêëèÍÎÏÌíîïìÖÓÔÒÕöóôòõÜÚÛüúûùÇç"
        semAcentos = "AAAAAAaaaaaEEEEeeeeIIIIiiiiOOOOOoooooUUUuuuuCc"
        i = 0
        while i < len(comAcentos):
            txt = txt.replace(str(comAcentos[i]), str(semAcentos[i]))
            i += 1
        return txt

    def month(self, month):
        switch = {
            "janeiro": "01",
            "fevereiro": "02",
            "março": "03",
            "abril": "04",
            "maio": "05",
            "junho": "06",
            "julho": "07",
            "agosto": "08",
            "setembro": "09",
            "outubro": "10",
            "novembro": "11",
            "dezembro": "12",
        }
        return switch.get(month.lower(), "Invalid input")

    def emoji_clean(self, txt):
        emoj = re.compile(
            "["
            u"\U0001F600-\U0001F64F"
            u"\U0001F300-\U0001F5FF"
            u"\U0001F680-\U0001F6FF"
            u"\U0001F1E0-\U0001F1FF"
            u"\U00002500-\U00002BEF"
            u"\U00002702-\U000027B0"
            u"\U00002702-\U000027B0"
            u"\U000024C2-\U0001F251"
            u"\U0001f926-\U0001f937"
            u"\U00010000-\U0010ffff"
            u"\u2640-\u2642"
            u"\u2600-\u2B55"
            u"\u200d"
            u"\u23cf"
            u"\u23e9"
            u"\u231a"
            u"\ufe0f"
            u"\u3030"
            "]+",
            re.UNICODE,
        )
        txt_cleaned = re.sub(emoj, "", txt)
        txt_cleaned = txt_cleaned.replace("\xF0\x9F\x9A\x80 \xC3", "")
        txt_cleaned = txt_cleaned.replace("\xF0\x9F\x9A\x80", "")
        return txt_cleaned

    def __init__(self, params, connection, total_spiders):
        self.id_organizacao = params["id"]
        self.url_lista_noticias = params["url_lista_noticias"]
        self.titulo = params["titulo"]
        self.imagem = params["imagem"]
        self.corpo = params["conteudo"]
        self.url_noticia = params["url_noticia"]
        self.url_proxima = params["url_proxima"]
        self.data = params["data"]
        self.connection = connection
        self.organizacao_nome = params["organizacao_nome"]
        self.url_site = params["url_site"]
        self.id_tipo = params["id_tipo"]
        self.done_to_exit = params["done_to_exit"]
        self.counter_to_exit = {}
        self.exit_for = False
        self.total_spiders = total_spiders
        self.completed_spiders = 0
        super().__init__()

    def closed(self, reason):
        self.completed_spiders += 1
        if self.completed_spiders >= self.total_spiders:
            if hasattr(self, "connection") and self.connection:
                self.connection.close()
                print("Conexão com o banco de dados fechada.")

    def start_requests(self):
        versao = "01/05/24 00H35"
        print("####################")
        print("##### Última atualização do crawler " + versao)
        print("####################")

        self.counter_to_exit[self.id_organizacao] = 0

        if not self.url_lista_noticias:
            print("URL de noticia cadastrada no BD inacessivel")
        else:
            yield scrapy.Request(url=self.url_lista_noticias, callback=self.parse)

    def parse(self, response):
        url_noticias = response.css(self.url_noticia).extract()
        for url_noticia_single in url_noticias:
            if not self.exit_for:
                yield response.follow(url_noticia_single, callback=self.parse_noticia)
            else:
                print("####################")
                print(
                    "##### EXIT do crawler por limite de notícias existentes da organização "
                    + self.organizacao_nome
                )
                print("####################")
                break

        if not self.exit_for:
            next_page = response.css(self.url_proxima).get() if self.url_proxima else False
            if next_page:
                yield response.follow(next_page, callback=self.parse)

    def parse_noticia(self, response):
        cur = self.connection.cursor(buffered=True)
        query2 = """SELECT url FROM organizacoes_noticias WHERE url = %s"""
        dados = (response.url,)
        cur.execute(query2, dados)
        results = cur.fetchall()

        # só insere se ainda não existir
        if len(results) == 0:
            titulo = response.css(self.titulo).extract_first()
            titulo = self.emoji_clean(titulo)

            data = response.css(self.data).extract_first().strip()
            corpo = response.css(self.corpo).get(default="").strip()
            corpo_sem_tags = bleach.clean(corpo, tags=[], strip=True).replace("\n", "")
            corpo_sem_tags = self.emoji_clean(corpo_sem_tags)

            if "(adsbygoogle = window.adsbygoogle || []).push({});" in corpo_sem_tags:
                corpo_sem_tags = corpo_sem_tags.replace(
                    "(adsbygoogle = window.adsbygoogle || []).push({});", ""
                ).strip()

            resumo = corpo_sem_tags[0:550]

            # normalização da data
            data = response.css(self.data).extract_first().strip()
            if "Z" in data:
                if "." in data:
                    data = data.split(".")[0] + "Z"
                data_objeto = datetime.strptime(data, "%Y-%m-%dT%H:%M:%SZ")
                data = data_objeto.strftime("%Y-%m-%d")
            elif "T" in data:
                data_objeto = datetime.strptime(data, "%Y-%m-%dT%H:%M:%S%z")
                data = data_objeto.strftime("%Y-%m-%d")
            elif "/" in data:
                data = data.split(" ")[0]
                dia, mes, ano = data.split("/")
                data = f"{ano}-{mes}-{dia}"
            elif "-" in data:
                data = data.split(" ")[0]
                partes = data.split("-")
                if len(partes[0]) == 4:
                    data_objeto = datetime.strptime(data, "%Y-%m-%d")
                else:
                    data_objeto = datetime.strptime(data, "%d-%m-%Y")
                data = data_objeto.strftime("%Y-%m-%d")
            elif "|" in data:
                data = data.split(" | ")
                data = data[2] + "-" + self.month(data[1]) + "-" + data[0]

            imagem_original = response.css(self.imagem).extract_first()
            imagem_local = ""

            if imagem_original:
                if "url" in imagem_original:
                    imagem_original = (
                        imagem_original.replace("url", "")
                        .replace("(", "")
                        .replace(")", "")
                    )

                if imagem_original.count("http") == 0:
                    imagem_original = self.url_site + imagem_original

                print("########### Imagem original:", imagem_original)

                imagem_response = requests.get(
                    imagem_original,
                    headers={
                        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.12; rv:55.0) Gecko/20100101 Firefox/55.0"
                    },
                )
                extensao_da_imagem = imagem_original.strip().split(".")[-1]

                imagem_local = titulo.strip()
                imagem_local = self.text_clean(imagem_local)
                imagem_local = "".join(
                    c if c.isalnum() or c.isspace() else " " for c in imagem_local
                )
                imagem_local = (
                    imagem_local.lower()
                    .replace("\n", "")
                    .replace(" ", "-")
                    .replace("--", "-")
                )
                imagem_local = f"{imagem_local}-{self.id_organizacao}.{extensao_da_imagem}"

                diretorio_destino = "content/img/news/"
                os.makedirs(diretorio_destino, exist_ok=True)
                caminho_completo = os.path.join(diretorio_destino, imagem_local)
                with open(caminho_completo, "wb") as arquivo:
                    arquivo.write(imagem_response.content)

            print("1.------------------------------------------------------------------")
            print("ORGANIZACAO =", self.organizacao_nome)
            print("RESUMO =", resumo)
            print("URL = ", response.url)
            print("DATA =", data)
            print("TITULO =", titulo)
            print("IMAGEM ORIGINAL = ", imagem_original)
            print("IMAGEM LOCAL = ", imagem_local)
            print("2.------------------------------------------------------------------")

            query = """
                INSERT INTO organizacoes_noticias
                  (url, titulo, imagem, imagem_local, resumo, data, conteudo, id_organizacao, id_tipo, ativo)
                VALUES
                  (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                ON DUPLICATE KEY UPDATE
                  titulo = VALUES(titulo),
                  imagem = VALUES(imagem),
                  imagem_local = VALUES(imagem_local),
                  resumo = VALUES(resumo),
                  data = VALUES(data),
                  conteudo = VALUES(conteudo),
                  id_organizacao = VALUES(id_organizacao),
                  id_tipo = VALUES(id_tipo),
                  ativo = VALUES(ativo)
            """

            dados = (
                response.url,        # url (PK)
                titulo,              # titulo
                imagem_original,     # imagem
                imagem_local,        # imagem_local
                resumo,              # resumo
                data,                # data
                corpo_sem_tags,      # conteudo
                self.id_organizacao, # id_organizacao
                self.id_tipo,
                1,                   # ativo (fixo = 1)
            )

            cur.execute(query, dados)
            cur.close()

        else:
            self.counter_to_exit[self.id_organizacao] = (
                self.counter_to_exit[self.id_organizacao] + 1
            )

            print("1.------------------------------------------------------------------")
            print(
                "Notícia já existe no BD =",
                response.url,
                "#",
                self.counter_to_exit[self.id_organizacao],
                "/",
                self.done_to_exit,
                ":",
                self.exit_for,
            )
            print("2.------------------------------------------------------------------")

            self.exit_for = (
                True
                if self.counter_to_exit[self.id_organizacao] >= self.done_to_exit
                else False
            )
