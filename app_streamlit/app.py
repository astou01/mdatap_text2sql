import re
import pandas as pd
import plotly.express as px
import requests
import snowflake.connector
import streamlit as st

st.set_page_config(
    page_title="WWI Analytics - Text-to-SQL",
    page_icon="❄️",
    layout="wide",
)

GOLD_SCHEMA_CONTEXT = """
Tu es un expert SQL Snowflake. Base : WWI_DB, Schéma : GOLD.

Tables et colonnes EXACTES (n'invente AUCUNE autre colonne) :
1. WWI_DB.GOLD.DIM_CUSTOMERS (
    CUSTOMER_ID, CUSTOMER_NAME, CUSTOMER_CATEGORY, CREDIT_LIMIT, ACCOUNT_OPENED_DATE, POSTAL_CODE
)
2. WWI_DB.GOLD.DIM_PRODUCTS (
    PRODUCT_ID, PRODUCT_NAME, BRAND, CATALOG_UNIT_PRICE, RECOMMENDED_RETAIL_PRICE, UNIT_MARGIN_POTENTIAL, TAX_RATE
)
3. WWI_DB.GOLD.FCT_SALES (
    SALE_ID, ORDER_ID, CUSTOMER_ID, PRODUCT_ID, ORDER_DATE, ORDER_YEAR, ORDER_MONTH, QUANTITY, UNIT_PRICE, NET_AMOUNT, GROSS_AMOUNT
)

Exemple de jointure valide :
SELECT c.CUSTOMER_CATEGORY, SUM(f.NET_AMOUNT) AS TOTAL_CA_HT
FROM WWI_DB.GOLD.FCT_SALES f
JOIN WWI_DB.GOLD.DIM_CUSTOMERS c ON f.CUSTOMER_ID = c.CUSTOMER_ID
GROUP BY c.CUSTOMER_CATEGORY
ORDER BY TOTAL_CA_HT DESC
LIMIT 100

Règles strictes Snowflake :
- Utilise UNIQUEMENT la syntaxe Snowflake (JAMAIS "SELECT TOP N", utilise toujours "LIMIT N" à la fin).
- Préfixe toujours les tables par WWI_DB.GOLD.
- Renvoie UNIQUEMENT la requête SQL SELECT ou WITH, sans texte explicatif.
"""


@st.cache_resource
def get_snowflake_connection():
    return snowflake.connector.connect(**st.secrets["snowflake"])


def extract_sql(raw_response: str) -> str:
    match = re.search(r"```(?:sql)?\s*(.*?)```", raw_response, re.DOTALL | re.IGNORECASE)
    sql = match.group(1).strip() if match else raw_response.strip()
    return sql.rstrip(";")


def is_safe_select(sql: str) -> bool:
    cleaned = sql.strip().upper()
    forbidden = ("INSERT ", "UPDATE ", "DELETE ", "DROP ", "ALTER ", "TRUNCATE ", "CREATE ", "GRANT ")
    return (cleaned.startswith("SELECT") or cleaned.startswith("WITH")) and not any(
        kw in cleaned for kw in forbidden
    )


def call_llm(prompt: str, provider: str, ollama_model: str, groq_key: str) -> str:
    if provider == "Ollama (Local)":
        resp = requests.post(
            "http://localhost:11434/api/generate",
            json={"model": ollama_model, "prompt": prompt, "stream": False},
            timeout=60,
        )
        resp.raise_for_status()
        return extract_sql(resp.json().get("response", ""))

    resp = requests.post(
        "https://api.groq.com/openai/v1/chat/completions",
        headers={"Authorization": f"Bearer {groq_key}", "Content-Type": "application/json"},
        json={
            "model": "llama-3.3-70b-versatile",
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0,
        },
        timeout=30,
    )
    resp.raise_for_status()
    return extract_sql(resp.json()["choices"][0]["message"]["content"])


def run_gold_query(sql: str) -> pd.DataFrame:
    conn = get_snowflake_connection()
    with conn.cursor() as cur:
        cur.execute("USE DATABASE WWI_DB;")
        cur.execute("USE SCHEMA GOLD;")
        cur.execute(sql)
        columns = [col[0] for col in cur.description]
        data = cur.fetchall()
    return pd.DataFrame(data, columns=columns)


st.title("❄️ Modern Data Platform — Assistant Text-to-SQL")
st.caption("Architecture : SQL Server ➔ DLT ➔ Snowflake (Bronze/Silver/Gold) ➔ dbt ➔ LLM + Streamlit")

with st.sidebar:
    st.header("⚙️ Configuration LLM")
    provider = st.radio("Moteur Text-to-SQL", ["Ollama (Local)", "Groq API (Gratuit)"])
    if provider == "Ollama (Local)":
        ollama_model = st.text_input("Modèle Ollama", value="qwen2.5:1.5b")
        groq_key = ""
    else:
        groq_key = st.text_input("Clé API Groq (gsk_...)", type="password")
        ollama_model = ""

    st.divider()
    st.subheader("💡 Questions d'exemple")
    exemples = [
        "Quel est le chiffre d'affaires HT total par catégorie de clients ?",
        "Quels sont les 10 produits générant le plus de chiffre d'affaires TTC ?",
        "Quelle est l'évolution mensuelle du chiffre d'affaires HT par année ?",
        "Quels sont les 5 meilleurs clients en volume de commandes ?",
    ]
    for ex in exemples:
        if st.button(ex, use_container_width=True):
            st.session_state["user_question"] = ex

question = st.text_input(
    "Posez votre question métier sur les ventes Wide World Importers :",
    value=st.session_state.get("user_question", ""),
    placeholder="Ex: Quel est le chiffre d'affaires HT par catégorie de client ?",
)

if st.button("Générer et exécuter sur Snowflake", type="primary") and question.strip():
    if provider == "Groq API (Gratuit)" and not groq_key:
        st.warning("Veuillez saisir votre clé API Groq dans la barre latérale.")
        st.stop()

    with st.spinner("Génération du SQL et interrogation de Snowflake GOLD..."):
        try:
            prompt = f"{GOLD_SCHEMA_CONTEXT}\n\nQuestion utilisateur : {question}\nSQL :"
            generated_sql = call_llm(prompt, provider, ollama_model, groq_key)

            if not is_safe_select(generated_sql):
                st.subheader("🧾 Requête SQL générée")
                st.code(generated_sql, language="sql")
                st.error("Requête bloquée : seules les requêtes SELECT sont autorisées.")
                st.stop()

            try:
                df = run_gold_query(generated_sql)
            except Exception as first_err:
                # Tentative d'auto-correction en renvoyant l'erreur Snowflake au LLM
                fix_prompt = (
                    f"{GOLD_SCHEMA_CONTEXT}\n\n"
                    f"La requête suivante a échoué sur Snowflake :\n{generated_sql}\n"
                    f"Erreur Snowflake : {first_err}\n"
                    "Corrige la requête SQL en respectant strictement les colonnes et la syntaxe Snowflake :"
                )
                generated_sql = call_llm(fix_prompt, provider, ollama_model, groq_key)
                if not is_safe_select(generated_sql):
                    raise first_err
                df = run_gold_query(generated_sql)

            st.subheader("🧾 Requête SQL exécutée")
            st.code(generated_sql, language="sql")

            if df.empty:
                st.warning("La requête s'est exécutée mais n'a retourné aucune donnée.")
            else:
                tab_data, tab_chart = st.tabs(["📊 Tableau des résultats", "📈 Visualisation"])
                with tab_data:
                    st.dataframe(df, use_container_width=True)
                with tab_chart:
                    num_cols = df.select_dtypes(include=["number"]).columns.tolist()
                    cat_cols = [c for c in df.columns if c not in num_cols]
                    if len(cat_cols) >= 1 and len(num_cols) >= 1:
                        fig = px.bar(df, x=cat_cols[0], y=num_cols[0], text_auto=".2s")
                        st.plotly_chart(fig, use_container_width=True)
                    else:
                        st.info("Données affichées sous forme métrique.")
        except Exception as e:
            st.subheader("🧾 Requête SQL générée")
            st.code(generated_sql if "generated_sql" in locals() else "", language="sql")
            st.error(f"Erreur Snowflake : {e}")
