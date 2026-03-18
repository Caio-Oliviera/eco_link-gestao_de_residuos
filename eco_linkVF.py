!pip install gspread googlemaps pandas flask flask-restful

import gspread
from google.oauth2.service_account import Credentials
import googlemaps
import pandas as pd
import hashlib
import re
from datetime import datetime, timedelta
from math import radians, sin, cos, sqrt, atan2

# Configuração de acesso ao Google Sheets e Google Maps
scope = ['https://spreadsheets.google.com/feeds', 'https://www.googleapis.com/auth/drive']
creds = Credentials.from_service_account_file('json aq', scopes=scope)
client = gspread.authorize(creds)

gmaps = googlemaps.Client(key='chave api aq')

# ---------------------+---------------------#

# Criptografar senhas
def criptografar_senha(senha):
    return hashlib.sha256(senha.encode()).hexdigest()

# Validação do email
def validar_email(email):
    regex = r'\S+@\S+\.\S+'
    return re.match(regex, email)

# Criar planilha para resíduos do restaurante
def criar_planilha_restaurante(nome_empresa):
    planilha = client.create(f"Resíduos - {nome_empresa}")
    planilha.share(None, perm_type='anyone', role='writer')
    sheet = planilha.get_worksheet(0)
    sheet.append_row(["Data", "Tipo de Resíduo", "Volume (kg)", "Descrição", "Latitude", "Longitude"])
    return planilha.url

# Criar planilha para coleta da fazenda
def criar_planilha_fazenda(nome_fazenda):
    planilha = client.create(f"Coletas - {nome_fazenda}")
    planilha.share(None, perm_type='anyone', role='writer')
    sheet = planilha.get_worksheet(0)
    sheet.append_row(["ID da Coleta", "Restaurante", "Data da Solicitação", "Tipo de Resíduo", "Volume (kg)", "Status", "Latitude", "Longitude"])
    return planilha.url

def calcular_distancia(lat1, lon1, lat2, lon2):
    # Converter as coordenadas de graus para radianos
    lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])

    # Diferença entre as latitudes e longitudes
    dlat = lat2 - lat1
    dlon = lon2 - lon1

    # Fórmula de Haversine
    a = sin(dlat / 2)**2 + cos(lat1) * cos(lat2) * sin(dlon / 2)**2
    c = 2 * atan2(sqrt(a), sqrt(1 - a))

    # Raio da Terra (em km)
    raio_terra = 6371.0

    # Calcular a distância em km
    distancia = raio_terra * c
    return distancia

# Obter fazenda responsável com base na localização do restaurante
def obter_fazenda_responsavel(lat_restaurante, lon_restaurante, sheet_fazendas, tipo_residuo=None, volume=None):
    try:
        # Obter dados das fazendas
        dados_fazendas = pd.DataFrame(sheet_fazendas.get_all_records())

        # Filtrar por capacidade e tipo de resíduo
        if tipo_residuo:
            dados_fazendas = dados_fazendas[dados_fazendas["Tipos de Resíduos Aceitos"].str.contains(tipo_residuo, na=False)]
        if volume:
            dados_fazendas = dados_fazendas[dados_fazendas["Capacidade Disponível (kg)"] >= volume]

        if dados_fazendas.empty:
            print("Nenhuma fazenda atende aos critérios para esta coleta.")
            return None

        # Calcular distâncias para cada fazenda
        distancias = dados_fazendas.apply(
            lambda row: calcular_distancia(lat_restaurante, lon_restaurante, row['Latitude'], row['Longitude']),
            axis=1
        )
        dados_fazendas["Distancia"] = distancias

        # Selecionar a fazenda mais próxima
        fazenda_mais_proxima = dados_fazendas.loc[dados_fazendas["Distancia"].idxmin()]
        return fazenda_mais_proxima["URL da Planilha de Coletas"]
    except Exception as e:
        print(f"Erro ao determinar a fazenda responsável: {str(e)}")
        return None

# ---------------------+---------------------#

# Cadastro de usuário (Restaurante ou Fazenda)
def cadastrar_usuario(sheet_restaurantes, sheet_fazendas):
    tipo = input("Digite 'R' para Restaurante ou 'F' para Fazenda: ").upper()
    tipo = "Restaurante" if tipo == "R" else "Fazenda"

    nome = input("Digite o nome da empresa: ")
    while True:
        email = input("Digite o email: ")
        if validar_email(email):
            break
        print("Email inválido.")

    senha = input("Digite a senha: ")
    endereco = input("Digite o endereço: ")

    # Coordenadas
    geocode_result = gmaps.geocode(endereco)
    if not geocode_result:
        return "Endereço inválido."
    latitude = geocode_result[0]['geometry']['location']['lat']
    longitude = geocode_result[0]['geometry']['location']['lng']

    # Planilha de resíduos ou de coletas
    if tipo == "Restaurante":
        planilha_url = criar_planilha_restaurante(nome)
        # Adicionar dados à planilha de restaurantes
        sheet_restaurantes.append_row([nome, tipo, email, criptografar_senha(senha), endereco, latitude, longitude, planilha_url])
    else:
        planilha_url = criar_planilha_fazenda(nome)
        # Adicionar dados à planilha de fazendas
        sheet_fazendas.append_row([nome, tipo, email, criptografar_senha(senha), endereco, latitude, longitude, planilha_url])

    return f"Usuário do tipo {tipo} cadastrado com sucesso!"

# ---------------------+---------------------#

# Autenticação do usuário
def autenticar_usuario(sheet_restaurantes, sheet_fazendas):
    email = input("Digite seu email: ")
    senha = input("Digite sua senha: ")
    senha_criptografada = criptografar_senha(senha)

    # Verificar nas planilhas separadas
    dados_restaurantes = pd.DataFrame(sheet_restaurantes.get_all_records())
    dados_fazendas = pd.DataFrame(sheet_fazendas.get_all_records())

    usuario_restaurante = dados_restaurantes[(dados_restaurantes["Email"] == email) & (dados_restaurantes["Senha"] == senha_criptografada)]
    usuario_fazenda = dados_fazendas[(dados_fazendas["Email"] == email) & (dados_fazendas["Senha"] == senha_criptografada)]

    if not usuario_restaurante.empty:
        print(f"Bem-vindo(a), {usuario_restaurante.iloc[0]['Nome da Empresa']}!")
        return usuario_restaurante.iloc[0]
    elif not usuario_fazenda.empty:
        print(f"Bem-vindo(a), {usuario_fazenda.iloc[0]['Nome da Empresa']}!")
        return usuario_fazenda.iloc[0]

    return False

def validar_dados_planilha(planilha_url):
    try:
        # Abrir a planilha e extrair os dados
        sheet = client.open_by_url(planilha_url).sheet1
        dados_residuos = pd.DataFrame(sheet.get_all_records())

        # Diagnóstico: Verificar os dados lidos
        print("Dados lidos da planilha:")
        print(dados_residuos.head())  # Exibir as primeiras linhas

        # Limpar e normalizar os nomes das colunas
        dados_residuos.columns = dados_residuos.columns.str.strip().str.lower()
        print("Colunas normalizadas:")
        print(dados_residuos.columns)

        # Garantir que a coluna "volume (kg)" seja convertida para float, tratando erros
        dados_residuos["volume (kg)"] = pd.to_numeric(
            dados_residuos["volume (kg)"], errors="coerce"
        )

        # Filtrar linhas inválidas e exibir aviso se necessário
        invalidos = dados_residuos[dados_residuos["volume (kg)"].isna()]
        if not invalidos.empty:
            print("\nLinhas com volumes inválidos detectadas e removidas:")
            print(invalidos)

        # Filtrar dados válidos
        dados_residuos = dados_residuos.dropna(subset=["volume (kg)"])

        residuos_validos = []
        for index, res in dados_residuos.iterrows():
            try:
                # Validar a data
                raw_data = str(res["data"]).strip().replace("'", "").replace('"', "")
                data = pd.to_datetime(raw_data, format='%Y-%m-%d', errors='coerce')
                if pd.isna(data):
                    raise ValueError(f"Data inválida: {raw_data}")

                # Validar o tipo de resíduo
                tipo_residuo = res.get("tipo de resíduo")
                if not isinstance(tipo_residuo, str) or not tipo_residuo.strip():
                    raise ValueError("Tipo de resíduo inválido.")

                # Validar o volume
                volume = float(res["volume (kg)"])  # Já garantimos que é float acima

                # Validar as coordenadas
                latitude = res.get("latitude")
                longitude = res.get("longitude")
                if not isinstance(latitude, (int, float)) or not isinstance(longitude, (int, float)):
                    raise ValueError("Coordenadas inválidas.")

                # Adicionar os dados válidos
                residuos_validos.append({
                    "Data": data,
                    "Tipo de Resíduo": tipo_residuo,
                    "Volume (kg)": volume,
                    "Latitude": latitude,
                    "Longitude": longitude,
                    "Descrição": res.get("descrição", "Sem descrição")
                })

            except Exception as e:
                print(f"Linha {index + 2} inválida: {str(e)}")
                continue

        return pd.DataFrame(residuos_validos)

    except Exception as e:
        print(f"Erro ao validar dados da planilha: {str(e)}")
        return pd.DataFrame()

# ---------------------+---------------------#

# Registrar resíduos no restaurante
def registrar_residuo(planilha_url, lat_restaurante, lon_restaurante):
    try:
        # Verificar se as coordenadas são números válidos
        lat_restaurante_float = float(lat_restaurante)
        lon_restaurante_float = float(lon_restaurante)

        # Mostrar as coordenadas antes da correção para verificação
        print(f"Coordenadas antes da correção: Latitude = {lat_restaurante}, Longitude = {lon_restaurante}")

        # Corrigir as coordenadas (dividir por 10 milhões)
        lat_restaurante_corrigido = lat_restaurante_float / 10000000
        lon_restaurante_corrigido = lon_restaurante_float / 10000000

        # Mostrar as coordenadas corrigidas
        print(f"Coordenadas corrigidas: Latitude = {lat_restaurante_corrigido}, Longitude = {lon_restaurante_corrigido}")

        # Abrir a planilha do restaurante
        sheet = client.open_by_url(planilha_url).sheet1

        # Solicitar dados do resíduo
        data = input("Digite a data (YYYY-MM-DD): ")
        data_obj = datetime.strptime(data, "%Y-%m-%d")  # Convertendo para objeto datetime
        tipo = input("Digite o tipo de resíduo (Orgânico, Plástico, etc.): ")
        volume = float(input("Digite o volume (kg): "))
        descricao = input("Digite uma breve descrição: ")

        # Usando f-string para formatar a saída
        print(f"Você registrou um resíduo de {tipo} com {volume} kg no dia {data_obj:%d/%m/%Y}.")

        # Adicionar dados à planilha (com as coordenadas corrigidas)
        sheet.append_row([data, tipo, volume, descricao, lat_restaurante_corrigido, lon_restaurante_corrigido])
        print("Resíduo registrado com sucesso!")
    except Exception as e:
        print(f"Erro ao registrar resíduo: {str(e)}")

def identificar_residuos_coletaveis(dados_residuos, limite_volume=50, limite_dias=7):
    try:
        hoje = pd.Timestamp.now()
        residuos_coletaveis = []

        # Garantir que os limites sejam números
        print(f"Tipo de limite_volume: {type(limite_volume)}, valor: {limite_volume}")
        print(f"Tipo de limite_dias: {type(limite_dias)}, valor: {limite_dias}")
        limite_volume = float(limite_volume)
        limite_dias = int(limite_dias)

        for index, res in dados_residuos.iterrows():
            # Diagnóstico: Verificar tipos de dados
            print(f"Linha {index + 1}:")
            print(f"Volume (kg): {res['Volume (kg)']} ({type(res['Volume (kg)'])})")
            print(f"Data: {res['Data']} ({type(res['Data'])})")

            # Garantir que o volume seja numérico
            volume = res["Volume (kg)"]
            if not isinstance(volume, (int, float)):
                print(f"Erro: Volume inválido na linha {index + 1}. Valor: {volume}")
                continue

            dias_armazenados = (hoje - res["Data"]).days

            # Condição para coleta
            if volume >= limite_volume or dias_armazenados >= limite_dias:
                residuos_coletaveis.append({
                    "Descrição": res["Descrição"],  # Inclui a descrição
                    "Volume (kg)": volume,
                    "Dias Armazenados": dias_armazenados,
                    "Latitude": res["Latitude"],
                    "Longitude": res["Longitude"]
                })

        return residuos_coletaveis

    except Exception as e:
        print(f"Erro ao identificar resíduos coletáveis: {e}")
        return []

def monitorar_residuos(planilha_url, limite_volume=50, limite_dias=7):
    try:
        # Validar dados da planilha
        print("Validando dados da planilha...")
        dados_residuos = validar_dados_planilha(planilha_url)

        # Garantir que a coluna "Volume (kg)" seja numérica
        dados_residuos["Volume (kg)"] = pd.to_numeric(dados_residuos["Volume (kg)"], errors="coerce")

        # Verificar se há valores inválidos
        if dados_residuos["Volume (kg)"].isnull().any():
           print("Atenção: Existem valores inválidos na coluna 'Volume (kg)'.")
           print(dados_residuos[dados_residuos["Volume (kg)"].isnull()])  # Mostra as linhas com erros

        # Opcional: Remover as linhas com valores inválidos
        dados_residuos = dados_residuos.dropna(subset=["Volume (kg)"])

        if dados_residuos.empty:
            print("Nenhum resíduo válido encontrado.")
            return

        # Consolidar resíduos por descrição
        print("Consolidando resíduos por descrição...")
        residuos_consolidados = dados_residuos.groupby("Descrição").agg({
            "Data": "min",  # Data mais antiga para o agrupamento
            "Tipo de Resíduo": "first",  # Assume que o tipo de resíduo é o mesmo
            "Volume (kg)": "sum",  # Soma dos volumes
            "Latitude": "first",  # Assume que as coordenadas são as mesmas
            "Longitude": "first"
        }).reset_index()

        print("\n==== Resíduos Consolidados ====")
        for index, res in residuos_consolidados.iterrows():
            print(f"Descrição: {res['Descrição']}, Volume Total: {res['Volume (kg)']} kg")

        # Identificar resíduos coletáveis
        print("Analisando resíduos coletáveis...")
        residuos_coletaveis = identificar_residuos_coletaveis(residuos_consolidados, limite_volume, limite_dias)

        if not residuos_coletaveis:
            print("Nenhum resíduo atende aos critérios de coleta.")
        else:
            print("\n==== Resíduos Coletáveis ====")
            for res in residuos_coletaveis:
                print(f"- Descrição: {res['Descrição']} | Volume: {res['Volume (kg)']} kg | Dias Armazenados: {res['Dias Armazenados']}")

    except Exception as e:
        print(f"Erro ao monitorar resíduos: {str(e)}")


# ---------------------+---------------------#

def criar_solicitacao_coleta(restaurante, tipo_residuo, volume, latitude, longitude):
    try:
        # Abrir a planilha de solicitações de coleta
        sheet_solicitacoes = client.open("Solicitações de Coleta").sheet1  # Substitua pelo nome correto da planilha

        # Dados a serem adicionados
        data_solicitacao = pd.Timestamp.now().strftime("%Y-%m-%d")  # Data atual no formato AAAA-MM-DD
        status = "Pendente"  # Status inicial da solicitação

        # Adicionar uma nova linha na planilha
        sheet_solicitacoes.append_row([
            restaurante,        # Nome do restaurante
            tipo_residuo,      # Tipo de resíduo
            volume,            # Volume do resíduo
            data_solicitacao,  # Data da solicitação
            status,            # Status da solicitação
            latitude,          # Latitude do restaurante
            longitude         # Longitude do restaurante
        ])
        print(f"Solicitação de coleta registrada com sucesso para o restaurante {restaurante}!")
    except Exception as e:
        print(f"Erro ao registrar solicitação de coleta: {str(e)}")

def solicitar_coleta_manual(planilha_url_residuos, nome_restaurante, latitude_restaurante, longitude_restaurante):
    try:
        # Acessar as planilhas
        planilha_residuos = client.open_by_url(planilha_url_residuos).sheet1
        solicitacoes = client.open("Solicitações de Coleta").sheet1  # Planilha de Solicitações

        # Obter dados de resíduos do restaurante
        dados_residuos = pd.DataFrame(planilha_residuos.get_all_records())
        if dados_residuos.empty:
            print("Nenhum resíduo registrado para solicitar coleta.")
            return

        # Exibir os resíduos disponíveis
        print("\n==== Resíduos Registrados ====")
        for index, res in dados_residuos.iterrows():
            print(f"{index + 1}. Descrição: {res['Descrição']}, Tipo: {res['Tipo de Resíduo']}, "
                  f"Volume: {res['Volume (kg)']} kg, Data: {res['Data']}")

        # Selecionar resíduos para coleta
        escolha = input("\nDigite os números dos resíduos que deseja incluir na coleta (separados por vírgula): ")
        indices_escolhidos = [int(i.strip()) - 1 for i in escolha.split(",") if i.strip().isdigit()]

        # Validar escolhas
        residuos_escolhidos = dados_residuos.iloc[indices_escolhidos]
        if residuos_escolhidos.empty:
            print("Nenhum resíduo válido selecionado.")
            return

        # Registrar as solicitações na planilha de coleta
        data_atual = datetime.now().strftime('%Y-%m-%d %H:%M:%S')  # Data e hora atuais
        status_coleta = "Pendente"  # Status inicial

        for _, res in residuos_escolhidos.iterrows():
            # Converter valores numéricos para tipos padrão do Python
            volume = float(res["Volume (kg)"])
            latitude = float(latitude_restaurante)
            longitude = float(longitude_restaurante)

            nova_linha = [
                nome_restaurante,       # Nome do Restaurante
                res["Tipo de Resíduo"], # Tipo de Resíduo
                volume,                 # Volume do Resíduo
                res["Descrição"],       # Descrição do Resíduo
                status_coleta,          # Status da Coleta
                data_atual,             # Data da Solicitação
                latitude,               # Latitude do Restaurante
                longitude               # Longitude do Restaurante
            ]
            solicitacoes.append_row(nova_linha)

        print("\nSolicitação de coleta manual registrada com sucesso!")
        print(f"Total de resíduos incluídos: {len(residuos_escolhidos)}")

    except Exception as e:
        print(f"Erro ao solicitar coleta manual: {e}")

# ---------------------+---------------------#

def visualizar_solicitacoes(nome_planilha_solicitacoes, nome_fazenda):
    """
    Visualiza solicitações pendentes e permite aceitar coletas.
    """
    try:
        # Acessar a planilha de solicitações pelo nome
        solicitacoes = client.open(nome_planilha_solicitacoes).sheet1
        dados_solicitacoes = pd.DataFrame(solicitacoes.get_all_records())
        print(f"Planilha de Solicitações: {nome_planilha_solicitacoes}")
        print(dados_solicitacoes)

        # Filtrar apenas solicitações pendentes
        pendentes = dados_solicitacoes[dados_solicitacoes["Status"] == "Pendente"]
        print("Solicitações Pendentes:")
        print(pendentes)

        if pendentes.empty:
            print("Nenhuma solicitação pendente para aceitar.")
            return

        # Exibir solicitações pendentes
        print("\n==== Solicitações Pendentes ====")
        for idx, (index, sol) in enumerate(pendentes.iterrows(), 1):
            print(f"{idx}. Restaurante: {sol['Restaurante']} | Tipo: {sol['Tipo de Resíduo']} | Volume: {sol['Volume (kg)']} kg")

        # Selecionar solicitações para aceitar
        escolha = input("\nDigite os números das solicitações que deseja aceitar (separados por vírgula): ").strip()
        indices_escolhidos = [int(i.strip()) for i in escolha.split(",") if i.strip().isdigit()]
        if not indices_escolhidos:
            print("Nenhuma solicitação válida selecionada.")
            return

        # Atualizar status das solicitações aceitas
        for idx in indices_escolhidos:
            if 1 <= idx <= len(pendentes):
                solicitacao_idx = pendentes.index[idx - 1]
                solicitacoes.update_cell(solicitacao_idx + 2, dados_solicitacoes.columns.get_loc("Status") + 1, "Aceito")
                solicitacoes.update_cell(solicitacao_idx + 2, dados_solicitacoes.columns.get_loc("Fazenda Responsável") + 1, nome_fazenda)
            else:
                print(f"Índice {idx} fora dos limites.")

        print("Solicitações aceitas com sucesso!")

    except Exception as e:
        print(f"Erro ao visualizar solicitações: {str(e)}")

def aceitar_solicitacao(nome_planilha_solicitacoes, planilha_dados_fazendas, email_fazenda):
    """
    Permite que a fazenda gerencie as coletas aceitas (agendar, finalizar ou excluir).
    """
    try:
        # Acessar a planilha de solicitações pelo nome
        solicitacoes = client.open(nome_planilha_solicitacoes).sheet1
        dados_solicitacoes = pd.DataFrame(solicitacoes.get_all_records())
        print(f"Planilha de Solicitações: {nome_planilha_solicitacoes}")
        print(dados_solicitacoes)

        # Obter URL da planilha de coleta da fazenda a partir dos dados
        fazendas = client.open(planilha_dados_fazendas).sheet1
        dados_fazendas = pd.DataFrame(fazendas.get_all_records())
        print(f"Planilha de Fazendas: {planilha_dados_fazendas}")
        print(dados_fazendas)

        fazenda = dados_fazendas[dados_fazendas["Email"] == email_fazenda]
        print(f"Dados da Fazenda: {email_fazenda}")
        print(fazenda)

        if fazenda.empty:
            print("Fazenda não encontrada nos dados.")
            return
        url_planilha_fazenda = fazenda.iloc[0]["URL da Planilha de Coletas"]
        planilha_fazenda = client.open_by_url(url_planilha_fazenda).sheet1

        # Filtrar coletas aceitas e agendadas
        aceitas_agendadas = dados_solicitacoes[dados_solicitacoes["Status"].isin(["Aceito", "Agendado"])]
        print("Solicitações Aceitas e Agendadas:")
        print(aceitas_agendadas)

        if aceitas_agendadas.empty:
            print("Nenhuma coleta aceita ou agendada para gerenciar.")
            return

        # Exibir solicitações aceitas e agendadas
        print("\n==== Coletas Aceitas e Agendadas ====")
        for idx, (index, sol) in enumerate(aceitas_agendadas.iterrows(), 1):
            print(f"{idx}. Restaurante: {sol['Restaurante']} | Tipo: {sol['Tipo de Resíduo']} | Volume: {sol['Volume (kg)']} kg | Data Agendada: {sol.get('Data Agendada', 'N/A')}")

        # Selecionar coleta para ação
        escolha = input("\nDigite o número da coleta que deseja gerenciar: ").strip()
        escolha = int(escolha) if escolha.isdigit() else None

        if escolha is None or escolha <= 0 or escolha > len(aceitas_agendadas):
            print("Escolha inválida.")
            return

        # Mapeando o índice escolhido ao índice real do DataFrame
        index_escolhido = aceitas_agendadas.index[escolha - 1]
        coleta = aceitas_agendadas.loc[index_escolhido]
        print("Coleta Selecionada:")
        print(coleta)

        # Perguntar qual ação realizar
        print("\nAções disponíveis:")
        print("1. Agendar coleta")
        print("2. Finalizar coleta")
        print("3. Excluir coleta (apenas se estiver atrasada)")
        acao = input("Escolha uma opção: ").strip()

        if acao == "1":
            # Agendar coleta
            data_agendada = input("Digite a data agendada para coleta (YYYY-MM-DD): ").strip()
            try:
                data_obj = datetime.strptime(data_agendada, "%Y-%m-%d")
                # Atualizar planilha de solicitações
                solicitacoes.update_cell(index_escolhido + 2, dados_solicitacoes.columns.get_loc("Data Agendada") + 1, str(data_agendada))
                solicitacoes.update_cell(index_escolhido + 2, dados_solicitacoes.columns.get_loc("Status") + 1, "Agendado")
                # Adicionar à planilha da fazenda
                # Adicionando dados corretamente alinhados
                nova_linha = [
                    str(coleta["Restaurante"]), str(data_agendada),
                    str(coleta["Tipo de Resíduo"]), float(coleta["Volume (kg)"]), "Agendado",
                    float(coleta["Latitude"]), float(coleta["Longitude"])
                ]
                planilha_fazenda.append_row(nova_linha, value_input_option="USER_ENTERED")
                print(f"Coleta agendada com sucesso para {data_agendada}.")
            except ValueError:
                print("Data inválida. Tente novamente.")
        elif acao == "2":
            # Finalizar coleta
            solicitacoes.update_cell(index_escolhido + 2, dados_solicitacoes.columns.get_loc("Status") + 1, "Finalizado")
            nova_linha = [
                str(coleta["Restaurante"]), str(coleta.get("Data Agendada", "")),
                str(coleta["Tipo de Resíduo"]), float(coleta["Volume (kg)"]), "Finalizado",
                float(coleta["Latitude"]), float(coleta["Longitude"])
            ]
            planilha_fazenda.append_row(nova_linha, value_input_option="USER_ENTERED")
            print("Coleta finalizada com sucesso!")
        elif acao == "3":
            # Excluir coletas atrasadas
            data_agendada = coleta.get("Data Agendada", "")
            if not data_agendada or pd.Timestamp.now() <= pd.to_datetime(data_agendada) + pd.Timedelta(days=7):
                print("Somente coletas atrasadas podem ser excluídas.")
                return
            solicitacoes.delete_row(index_escolhido + 2)
            print("Coleta excluída com sucesso.")
        else:
            print("Opção inválida.")

    except Exception as e:
        print(f"Erro ao aceitar solicitação: {str(e)}")



# ---------------------+---------------------#

def menu_restaurante(usuario):
    planilha_url_residuos = usuario['URL da Planilha de Resíduos']
    latitude_restaurante = usuario['Latitude']
    longitude_restaurante = usuario['Longitude']

    while True:
        print("\n==== Gestão de Resíduos ====")
        print("1. Registrar novo resíduo")
        print("2. Monitorar resíduos")
        print("3. Solicitar coleta manual")
        print("4. Sair")

        escolha = input("Escolha uma opção: ")

        if escolha == "1":
            registrar_residuo(planilha_url_residuos, latitude_restaurante, longitude_restaurante)
        elif escolha == "2":
            monitorar_residuos(planilha_url_residuos)
        elif escolha == "3":
            solicitar_coleta_manual(planilha_url_residuos, usuario['Nome da Empresa'], latitude_restaurante, longitude_restaurante)
        elif escolha == "4":
            print("Saindo do menu de resíduos...")
            break
        else:
            print("Opção inválida. Tente novamente.")

def menu_fazenda(usuario):
    nome_planilha_solicitacoes = "Solicitações de Coleta"  # Nome da planilha de solicitações
    planilha_dados_fazendas = "dados de fazendas"  # Nome da planilha de dados das fazendas

    while True:
        print("\n==== Menu Fazenda ====")
        print("1. Visualizar e aceitar solicitações de coleta")
        print("2. Gerenciar coletas aceitas (agendar, finalizar, excluir)")
        print("3. Sair")

        escolha = input("Escolha uma opção: ").strip()

        if escolha == "1":
            visualizar_solicitacoes(nome_planilha_solicitacoes, usuario["Nome da Empresa"])
        elif escolha == "2":
            aceitar_solicitacao(nome_planilha_solicitacoes, planilha_dados_fazendas, usuario["Email"])
        elif escolha == "3":
            print("Saindo do menu da fazenda...")
            break
        else:
            print("Opção inválida. Tente novamente.")

# ---------------------+---------------------#

def main():

    sheet_restaurantes = client.open("dados de restaurantes").sheet1
    sheet_fazendas = client.open("dados de fazendas").sheet1

    while True:
        print("\n==== Sistema Ecolink ====")
        print("1. Cadastrar novo usuário")
        print("2. Fazer login")
        print("3. Sair")

        escolha = input("Escolha uma opção: ")

        if escolha == "1":
            resultado = cadastrar_usuario(sheet_restaurantes, sheet_fazendas)
            print(resultado)
        elif escolha == "2":
            usuario = autenticar_usuario(sheet_restaurantes, sheet_fazendas)
            if usuario is not False:
                if usuario['Tipo'] == 'Restaurante':
                    menu_restaurante(usuario)  # Menu para restaurantes
                else:
                    menu_fazenda(usuario)  # Menu para fazendas
        elif escolha == "3":
            print("Encerrando o sistema. Até logo!")
            break
        else:
            print("Opção inválida. Tente novamente.")

if __name__ == "__main__":
    main()