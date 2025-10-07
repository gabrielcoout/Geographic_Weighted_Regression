import requests
import pandas as pd
import unicodedata

def compare_uniques(s1: pd.Series, s2: pd.Series):
    """
    Compara os valores únicos de duas Series.
    
    Retorna:
      - somente_em_s1: valores únicos que estão em s1 e não em s2
      - somente_em_s2: valores únicos que estão em s2 e não em s1
      - em_ambas: valores únicos que aparecem nas duas
    """
    set1 = set(s1.unique())
    set2 = set(s2.unique())
    
    somente_em_s1 = set1 - set2
    somente_em_s2 = set2 - set1
    em_ambas = set1 & set2
    
    return {
        "somente_em_s1": somente_em_s1,
        "somente_em_s2": somente_em_s2,
        "em_ambas": em_ambas
    }


def get_municipio_info(municipio):
    """
    Se 'municipio' for string -> busca por nome
    Se 'municipio' for int ou numérico -> busca por código IBGE
    """
    try:
        # Se for código (int ou string numérica)
        if isinstance(municipio, (int, float)) or (isinstance(municipio, str) and municipio.isdigit()):
            url = f"https://servicodados.ibge.gov.br/api/v1/localidades/municipios/{int(municipio)}"
            response = requests.get(url)
            response.raise_for_status()
            m = response.json()
        else:
            # Caso seja nome -> busca todos e filtra
            url = "https://servicodados.ibge.gov.br/api/v1/localidades/municipios"
            response = requests.get(url)
            response.raise_for_status()
            municipios = response.json()
            m = next((mm for mm in municipios if mm["nome"].lower() == municipio.lower()), None)
            if m is None:
                return None

        return {
            "id": m["id"],
            "nome": m["nome"],
            "microrregiao": m["microrregiao"]["nome"],
            "mesorregiao": m["microrregiao"]["mesorregiao"]["nome"],
            "UF": m["microrregiao"]["mesorregiao"]["UF"]["nome"],
            "sigla_UF": m["microrregiao"]["mesorregiao"]["UF"]["sigla"],
            "regiao": m["microrregiao"]["mesorregiao"]["UF"]["regiao"]["nome"],
        }

    except requests.RequestException as e:
        print("Erro na requisição:", e)
        return None

def listar_outliers(df, cols=None, factor=1.5):
    """
    Retorna as linhas do DataFrame que contêm outliers, usando o método IQR.

    Parâmetros:
    - df: pd.DataFrame
    - cols: lista de colunas a verificar. Se None, todas as numéricas são usadas.
    - factor: multiplicador do IQR (padrão 1.5)

    Retorna:
    - DataFrame com linhas que contêm outliers
    """
    if cols is None:
        cols = df.select_dtypes(include='number').columns.tolist()
    
    mask_total = pd.Series(False, index=df.index)
    
    for col in cols:
        Q1 = df[col].quantile(0.25)
        Q3 = df[col].quantile(0.75)
        IQR = Q3 - Q1
        lower_bound = Q1 - factor * IQR
        upper_bound = Q3 + factor * IQR
        mask = (df[col] < lower_bound) | (df[col] > upper_bound)
        mask_total = mask_total | mask  # acumula linhas com qualquer outlier
    
    return df[mask_total]
    
def rm_outliers(df, cols=None, factor=1.5):
    """
    Remove outliers de colunas numéricas de um DataFrame usando o método do IQR.

    Parâmetros:
    - df: pd.DataFrame
    - cols: lista de colunas a considerar. Se None, todas as colunas numéricas serão usadas.
    - factor: multiplicador do IQR (padrão 1.5, comum para boxplot)

    Retorna:
    - DataFrame sem outliers
    """
    df_clean = df.copy()
    
    if cols is None:
        cols = df_clean.select_dtypes(include='number').columns.tolist()
    
    for col in cols:
        Q1 = df_clean[col].quantile(0.25)
        Q3 = df_clean[col].quantile(0.75)
        IQR = Q3 - Q1
        lower_bound = Q1 - factor * IQR
        upper_bound = Q3 + factor * IQR
        df_clean = df_clean[(df_clean[col] >= lower_bound) & (df_clean[col] <= upper_bound)]
    
    return df_clean

def padroniza(nome):
    if not isinstance(nome, str):
        return nome
    nome = nome.replace(" (SP)", "")
    nome_sem_acentos = unicodedata.normalize('NFKD', nome).encode('ASCII', 'ignore').decode('ASCII')
    return nome_sem_acentos.upper().strip()