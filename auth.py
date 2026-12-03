from flask import Flask, redirect, request, jsonify
import requests
import json
import os

app = Flask(__name__)

CLIENT_ID = "1562441198503862302"
CLIENT_SECRET = "JET12Hx4RJKe0MT2x5axG79djf3mDOWR"
BOT_TOKEN = "MTU2MjQ0MTE5ODUwMzg2MjMwMg.Ggbk_z.vPmxKGUV5gkbBvUTMiS6zcKpV1Q6gG4xYJNHQA"
GUILD_ID = "1564279969662894100"
REDIRECT_URI = "https://SEU-APP.up.railway.app/callback"
TOKENS_FILE = "tokens.json"

OAUTH_URL = (
    f"https://discord.com/oauth2/authorize"
    f"?client_id={CLIENT_ID}"
    f"&redirect_uri={requests.utils.quote(REDIRECT_URI)}"
    f"&response_type=code"
    f"&scope=identify%20guilds.join"
)

def load_tokens():
    if os.path.exists(TOKENS_FILE):
        with open(TOKENS_FILE, "r") as f:
            return json.load(f)
    return {}

def save_token(user_id, data):
    tokens = load_tokens()
    tokens[user_id] = data
    with open(TOKENS_FILE, "w") as f:
        json.dump(tokens, f, indent=2)

@app.route("/")
def index():
    return redirect(OAUTH_URL)

@app.route("/callback")
def callback():
    code = request.args.get("code")
    if not code:
        return "Erro: sem código.", 400
    r = requests.post("https://discord.com/api/oauth2/token", data={
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
        "grant_type": "authorization_code",
        "code": code,
        "redirect_uri": REDIRECT_URI,
    })
    token_data = r.json()
    access_token = token_data.get("access_token")
    refresh_token = token_data.get("refresh_token")
    if not access_token:
        return f"Erro ao pegar token: {token_data}", 400
    user_r = requests.get("https://discord.com/api/users/@me", headers={
        "Authorization": f"Bearer {access_token}"
    })
    user = user_r.json()
    user_id = user["id"]
    username = user.get("username", "?")
    save_token(user_id, {
        "username": username,
        "access_token": access_token,
        "refresh_token": refresh_token,
    })
    requests.put(
        f"https://discord.com/api/guilds/{GUILD_ID}/members/{user_id}",
        headers={
            "Authorization": f"Bot {BOT_TOKEN}",
            "Content-Type": "application/json",
        },
        json={"access_token": access_token},
    )
    return f"✅ {username} autenticado!"

@app.route("/pull")
def pull_all():
    tokens = load_tokens()
    results = []
    for user_id, data in tokens.items():
        r = requests.put(
            f"https://discord.com/api/guilds/{GUILD_ID}/members/{user_id}",
            headers={
                "Authorization": f"Bot {BOT_TOKEN}",
                "Content-Type": "application/json",
            },
            json={"access_token": data["access_token"]},
        )
        results.append({"user": data["username"], "status": r.status_code})
    return jsonify(results)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
