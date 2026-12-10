import config
from auth import require_bearer_token
from flask import Flask, jsonify, render_template, send_from_directory
from requests_oauthlib import OAuth1Session
from ai import genText, genImage, getImagePrompt

app = Flask(__name__)

twitter = OAuth1Session(
    config.CONSUMER_KEY,
    client_secret=config.CONSUMER_SECRET,
    resource_owner_key=config.ACCESS_TOKEN,
    resource_owner_secret=config.ACCESS_TOKEN_SECRET,
)

SECRET_BEARER_TOKEN = config.SECRET_KEY


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/static/favicon.ico")
def fav():
    return send_from_directory(app.static_folder, 'favicon.ico')


@app.route('/tweet', methods=['POST'])
@require_bearer_token(SECRET_BEARER_TOKEN)
def tweet():
    try:
        generatedText = genText()
        imagePrompt = getImagePrompt(generatedText)
        generatedImage, generatedImageName = genImage(imagePrompt)

        creds = twitter.get("https://api.twitter.com/1.1/account/verify_credentials.json")
        creds.raise_for_status()
        print("Authentication ✅")

        with open(f"images/{generatedImageName}", "rb") as media_file:
            upload = twitter.post(
                "https://upload.twitter.com/1.1/media/upload.json",
                files={"media": media_file},
            )
        upload.raise_for_status()
        image_id = upload.json()["media_id_string"]

        posted = twitter.post(
            "https://api.twitter.com/2/tweets",
            json={"text": generatedText, "media": {"media_ids": [image_id]}},
        )
        posted.raise_for_status()

        response = {
            'image_id': image_id,
            'generatedText': generatedText,
            'imagePrompt': imagePrompt,
            'message': "Tweet posted successfully! ✅"
        }
        return jsonify(response)

    except Exception as e:
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    app.run(debug=True)
