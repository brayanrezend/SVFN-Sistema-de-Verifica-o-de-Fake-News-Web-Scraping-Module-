# SVFN — Sistema de Verificação de Fake News (Web Scraping Module)

Este repositório contém o módulo completo de Web Scraping utilizado para coletar notícias automaticamente de múltiplas fontes, padronizar seus dados e armazená-los em um banco MySQL estruturado. O sistema permite monitorar sites de notícias e checagem de fatos, baixar textos, imagens, normalizar datas e classificar automaticamente cada organização como **verdadeira**, **falsa** ou qualquer categoria cadastrada na tabela `tipos`.

O crawler é desenvolvido com **Python + Scrapy**, e pode ser executado tanto localmente quanto via **Docker**.

---

## 📌 Funcionalidades

- Coleta automática de notícias de diferentes sites.
- Parametrização completa via banco de dados (nenhum seletor é hardcoded).
- Normalização de datas em formatos heterogêneos.
- Download automático de imagens e organização local no diretório `content/img/news/`.
- Remoção de HTML, anúncios, emojis e ruídos do texto.
- Armazenamento seguro em MySQL utilizando:
- Classificação automática de acordo com o tipo da organização (`id_tipo`).
- Logs de execução gravados em `adm_crawlers_analytics`.
- Encerramento inteligente quando um limite de notícias repetidas é atingido.
- Execução padronizada via Docker.

---

## 🛠️ Instalação Local

Crie a pasta content/img/news na raiz do projeto

Rode na raiz - docker compose up -d

Rode dentro de crawling - docker build -t svfn/crawler .

Rode na raiz - docker run --rm -it --network host -v $(pwd):/app -w /app/crawling svfn/crawler python main.py


🧩 Banco de Dados — Estrutura

tipos - CREATE TABLE `tipos` (
  `id` tinyint(3) unsigned NOT NULL AUTO_INCREMENT,
  `nome` varchar(50) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_tipos_nome` (`nome`)
) ENGINE=InnoDB DEFAULT CHARSET=latin1;

organizacoes - CREATE TABLE `organizacoes` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `nome` varchar(255) NOT NULL,
  `id_tipo` tinyint(3) unsigned NOT NULL DEFAULT '1',
  `url_site` varchar(255) DEFAULT NULL,
  `logo` varchar(255) DEFAULT NULL,
  `ativo` int(11) NOT NULL DEFAULT '0',
  PRIMARY KEY (`id`),
  KEY `fk_organizacoes_tipos` (`id_tipo`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8;

organizacoes_configuracoes_noticias - CREATE TABLE `organizacoes_configuracoes_noticias` (
  `id_organizacao` int(11) NOT NULL,
  `url_lista_noticias` varchar(255) NOT NULL,
  `titulo` varchar(255) NOT NULL,
  `imagem` varchar(255) DEFAULT NULL,
  `conteudo` varchar(255) NOT NULL,
  `url_noticia` varchar(255) NOT NULL,
  `data` varchar(255) NOT NULL,
  `url_proxima` varchar(255) DEFAULT NULL,
  `capa` int(11) DEFAULT '0',
  `ativo` int(11) DEFAULT '1',
  PRIMARY KEY (`id_organizacao`,`url_lista_noticias`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8;

organizacoes_noticias - CREATE TABLE `organizacoes_noticias` (
  `url` varchar(255) NOT NULL,
  `titulo` varchar(255) NOT NULL,
  `imagem` longtext,
  `imagem_local` varchar(255) DEFAULT NULL,
  `resumo` longtext NOT NULL,
  `data` date NOT NULL,
  `conteudo` longtext NOT NULL,
  `id_organizacao` int(11) NOT NULL,
  `id_tipo` tinyint(3) unsigned NOT NULL DEFAULT '1',
  `ativo` int(11) NOT NULL DEFAULT '0',
  PRIMARY KEY (`url`),
  KEY `fk_org_noticias_tipos` (`id_tipo`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8;

adm_crawlers_analytics - CREATE TABLE `adm_crawlers_analytics` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `robo` varchar(255) NOT NULL,
  `data_hora_inicio` datetime NOT NULL,
  `data_hora_fim` datetime DEFAULT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=latin1;