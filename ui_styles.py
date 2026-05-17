def mercedes_style():
    return """
    <style>
        .stApp {
            background: linear-gradient(135deg, #f6f6f6 0%, #ffffff 48%, #eeeeee 100%);
            color: #111111;
        }

        .block-container {
            max-width: 1180px;
            padding-top: 2.0rem;
            padding-bottom: 3rem;
        }

        #MainMenu {visibility: hidden;}
        footer {visibility: hidden;}
        header {visibility: hidden;}

        h1, h2, h3 {
            font-family: "Inter", "Segoe UI", sans-serif;
            letter-spacing: -0.02em;
        }

        .hero-card {
            background: radial-gradient(circle at top right, #2b2b2b 0%, #090909 45%, #000000 100%);
            color: #ffffff;
            border-radius: 22px;
            padding: 30px 34px;
            margin-bottom: 22px;
            box-shadow: 0 22px 60px rgba(0,0,0,0.20);
            border: 1px solid rgba(255,255,255,0.10);
        }

        .hero-topline {
            color: #bdbdbd;
            font-size: 0.76rem;
            letter-spacing: 0.17em;
            text-transform: uppercase;
            margin-bottom: 9px;
        }

        .hero-title {
            font-size: 2.35rem;
            font-weight: 650;
            margin-bottom: 10px;
        }

        .hero-subtitle {
            color: #d7d7d7;
            font-size: 1.0rem;
            max-width: 820px;
            line-height: 1.55;
        }

        .red-accent {
            color: #d4001a;
        }

        .metric-card {
            background: rgba(255,255,255,0.95);
            border: 1px solid #e6e6e6;
            border-radius: 18px;
            padding: 18px 20px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.06);
            height: 100%;
        }

        .section-card {
            background: rgba(255,255,255,0.96);
            border: 1px solid #e6e6e6;
            border-radius: 20px;
            padding: 22px 24px;
            box-shadow: 0 14px 35px rgba(0,0,0,0.07);
            margin-top: 18px;
            margin-bottom: 18px;
        }

        .small-label {
            font-size: 0.72rem;
            text-transform: uppercase;
            letter-spacing: 0.12em;
            color: #707070;
            margin-bottom: 4px;
        }

        .big-number {
            font-size: 1.58rem;
            font-weight: 650;
            color: #111111;
            line-height: 1.2;
        }

        .muted-text {
            color: #666666;
            font-size: 0.92rem;
            line-height: 1.5;
        }

        .stButton > button {
            border-radius: 999px;
            border: 1px solid #cfcfcf;
            background: #ffffff;
            color: #111111;
            padding: 0.45rem 1rem;
            transition: all 0.2s ease;
            font-size: 0.86rem;
        }

        .stButton > button:hover {
            border-color: #111111;
            color: #d4001a;
            background: #f7f7f7;
        }

        div[data-testid="stDataFrame"] {
            border-radius: 14px;
            overflow: hidden;
        }

        .streamlit-expanderHeader {
            font-weight: 600;
        }

        .status-pill {
            display: inline-block;
            padding: 5px 10px;
            border-radius: 999px;
            background: #111111;
            color: #ffffff;
            font-size: 0.78rem;
            margin-right: 6px;
        }

        .status-pill-red {
            display: inline-block;
            padding: 5px 10px;
            border-radius: 999px;
            background: #d4001a;
            color: #ffffff;
            font-size: 0.78rem;
            margin-right: 6px;
        }
    </style>
    """