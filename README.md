This is a voice assistant inspired by GLaDOS from Portal. It listens for a wake word, records speech, sends the request to an AI model, generates a spoken response, and delivers it through a speaker.

This project grew out of a personal experiment/tinkering. It was built to be fun, to learn how the different pieces fit together, and to make a GLaDOS-style assistant work with the hardware I had available.

It is shared in case someone else finds it useful. It is not a polished, plug-and-play product or a promise of ongoing development.
A note before you dive in: please feel free to use this project however you like: run it, modify it, take pieces for your own projects, fork it, or use it as a starting point for something completely different.

A few expectations to set:
- This is a personal project, shared as-is. It was built around my own hardware, network, and preferences.
- Don't expect frequent updates. I may improve it when I feel like tinkering with it, but there is no release schedule or roadmap.
- Don't expect support. I can't promise to answer setup questions, troubleshoot other people's installations, or adapt the code to different hardware.
- Your setup will probably need changes. IP addresses, device names, audio settings, API configuration, paths, and service definitions may all need adapting.
- Yes, AI was used in this project. It mainly served the purpose of teaching and fixing errors, but many portions of code have been written by artificial intelligence. 
- There are no guarantees. It may be incomplete, fragile, outdated, or unsuitable for a particular use. Make sure to review everything before running to ensure you're comfortable with doing so.
If it helps you build something cool, that's great. If you take it in a completely different direction, that's great too.
What it does:

The main assistant runs on a Raspberry Pi and uses a second computer for the heavier AI and text-to-speech work.

The general flow is:
1. Listen for the wake word.
2. Record speech until the user stops talking.
3. Convert the recording into text.
4. Send the text to a locally hosted language model.
5. Turn the response into speech using a locally hosted text-to-speech voice.
6. Play the audio through the speaker.

It also includes a small terminal-style interface, a silent/text mode, a web control panel, weather and news commands, and an Arduino-connected status/alert setup.
Features
- Wake-word-based voice interaction using Vosk.
- Silence-based recording, rather than requiring a manual key press to finish recording.
- Local AI responses through Ollama.
- GLaDOS-inspired model/personality.
- Local text-to-speech using a Piper voice model through sherpa-onnx.
- Separate TTS server so the Raspberry Pi doesn't have to do all the processing.
- Terminal UI built with Tkinter, styled around the Aperture Science aesthetic.
- Silent mode, which displays responses without speaking them.
- Browser-based control panel for selected commands.
- Weather reports and severe-weather alert handling.
- News summaries.
- Optional Arduino integration for a buzzer, temperature monitoring, and an LCD status display.
- Optional secondary display using an Android-based smart picture frame and kiosk software.

Some features depend on external services, API access, or additional hardware. See the requirements below.

Hardware:
The original setup was built around the following arrangement. Equivalent hardware may work, but it will likely require configuration changes.
Main assistant
- Raspberry Pi 3 — runs the main Python application, audio input/output, terminal UI, and web control panel.
- USB microphone — used for voice input. The code includes name-based device detection, but the device-name match may need changing.
- Speaker or audio output — used to play generated speech.
- Network connection — the Pi needs to communicate with the computer running Ollama and the TTS server.

A separate Linux computer runs:
- Ollama and the language model.
- The Flask-based text-to-speech server.
- sherpa-onnx and the Piper voice model.
This machine needs enough memory and processing capability to run the chosen model. The original setup used an older Lenovo laptop, but performance will vary considerably with different hardware and models.
Optional Arduino hardware
The Arduino integration in the original setup uses:
- Arduino Uno.
- Active buzzer module.
- Thermistor temperature sensor module.
- I2C LCD1602 display.
The Arduino integration is optional if you only want the voice assistant. The code and wiring will need adapting to your own board, modules, and pin assignments.

Important: The thermistor setup is an experimental temperature-monitoring feature, not a certified fire-detection or life-safety system. Do not rely on it to protect people or property.

The original build also repurposed an Android-based smart picture frame as a dedicated display, using Fully Kiosk Browser to show the assistant's web control panel.

This involved device-specific Android configuration and workarounds. It is entirely optional and should not be considered a standard requirement. It was mostly a personal challenge/fun attempt to "hack" otherwise-unused hardware.

Software and external dependencies: expect to install and configure several separate components. This is not a single self-contained application.
Python 3:	Main application and supporting services
Ollama:	Runs the local language model
GLaDOS-tuned model for Ollama:	Provides the assistant's response generation and personality
Vosk:	Wake-word / speech-recognition functionality
sherpa-onnx:	Runs the local text-to-speech pipeline
Piper voice model:	Supplies the synthesized voice
Flask:	Hosts the TTS service and web control panel
Tkinter:	Terminal-style desktop interface
PyAudio:	Audio input
Arduino IDE / toolchain:	Needed if using the Arduino integration
Fully Kiosk Browser:	Optional dedicated display setup


You will need to install these yourself and check their current installation instructions. Package versions, operating-system compatibility, and model formats can change.
Models are separate downloads. The model files are not something you should assume are included with the Python code.

At minimum, plan to obtain and configure:
1. An Ollama model: The original setup used a third-party, approximately 3-billion-parameter model tuned for a GLaDOS-style persona. You will need to obtain a compatible model separately, install/import it into Ollama, and configure the application to use its local model name.
2. A Piper voice model: The original TTS setup used a GLaDOS-style Piper voice model through sherpa-onnx. You will need to obtain the model files separately and configure the TTS server with their locations.
Model names, availability, licenses, and download locations are controlled by their respective providers or creators. Check those terms before downloading or redistributing model files. I got mine from here: https://k2-fsa.github.io/sherpa/onnx/tts/all/
API keys and online services: The AI and TTS components run locally in the original architecture, but some of the assistant's extra features use external services.

Depending on which features you enable, you may need:
TOMORROW_API_KEY:	Weather conditions from Tomorrow.io
NEWSAPI_KEY:	News headlines from NewsAPI
NWS_HEADERS contact email:	Identifying the client when requesting alerts from the US National Weather Service
LAT and LON:	Location used for weather information


The National Weather Service alert endpoint does not require an API key in this setup, but the request should include a real contact email.

Weather and news features will not work until their configuration is supplied. You can also disable or adapt those features if you don't want external API dependencies.

Bring your own API keys. Any required accounts, API keys, usage limits, subscriptions, and service terms are your responsibility. Availability and pricing can change.

Do not commit API keys, passwords, tokens, private IP details, or other credentials to a public repository. Use environment variables or a local configuration file excluded from version control. If you publish a fork, check it for credentials before pushing.
How the pieces fit together:

The original setup separates the work across two computers:
                  ┌─────────────────────────┐
                  │       USB Microphone      │
                  └────────────┬────────────┘
                               │
                               ▼
┌──────────────────────────────────────────────────┐
│                  Raspberry Pi                         │
│                                                       │
│  Wake word / speech input                             │
│  Main Python application                              │
│  Tkinter terminal UI                                  │
│  Web control panel                                    │
│  Weather, news, and Arduino integrations              │
└──────────────────────┬───────────────────────────┘
                         │   Local network requests
                         ▼
┌──────────────────────────────────────────────────┐
│             Second Linux Computer                     │
│                                                       │
│  Ollama + GLaDOS-tuned language model                 │
│  Flask TTS server                                     │
│  sherpa-onnx + Piper voice model                      │
└──────────────────────┬───────────────────────────┘
                         │ Generated audio
                         ▼
               Raspberry Pi speaker
The Raspberry Pi handles the interaction and orchestration. The second computer handles language generation and speech synthesis. In the original build, the two machines were connected directly over Ethernet with static addresses; your network configuration can be different, provided the Pi can reach the relevant services.


Configuration you'll likely need to change:
The code was written for one particular collection of devices. Before running it, expect to review and adapt:
- IP addresses and ports for the Ollama and TTS servers.
- Ollama model name and endpoint.
- Piper model and configuration file paths.
- Microphone device-name matching and audio thresholds.
- Speaker/audio output configuration.
- Weather coordinates and API configuration.
- News API configuration.
- Arduino serial port and pin assignments.
- Linux usernames, home directories, virtual-environment paths, and systemd service files.
- Any Android display or kiosk settings, if you choose to recreate that part.
The original setup used a Raspberry Pi and a second Debian-based Linux machine. Other distributions and hardware may need different package names, service configuration, permissions, or audio setup.

Getting it running:
There isn't a universal one-command installer. The original system was assembled and configured manually around specific devices, so treat this as a project to explore and adapt rather than a turnkey installation.

A sensible high-level order is:
1. Prepare the hardware. Set up the Raspberry Pi, microphone, speaker, and a second computer for the AI and TTS services.
2. Install Ollama. Install Ollama on the second computer, obtain a compatible GLaDOS-tuned model, and make sure it responds locally.
3. Set up text-to-speech. Obtain the Piper voice model, install/configure sherpa-onnx, and get the TTS server running on the second computer.
4. Prepare the Pi's Python environment. Install the project's Python dependencies and configure audio input/output.
5. Configure the network. Set the Ollama and TTS server addresses in the application and verify that the Pi can reach both.
6. Configure optional services. Add your own weather/news API credentials and location settings if you want those features.
7. Test the application manually. Get the individual services working before setting up automatic startup.
8. Set up optional hardware. Add the Arduino and/or dedicated display only if you want those parts of the build.
The project state and code may not be perfectly in sync as development continues, so use the actual files as the source of truth when configuring things.

A few practical notes:
- Ollama is local, but the model is not included. You need to install Ollama and obtain the model separately.
- The voice is a separate model too. The TTS server needs the Piper model files and a working sherpa-onnx installation.
- The second computer matters. Running both model services on the Pi is not how the original setup was designed.
- Hardware-specific settings are normal. Audio device names, thresholds, serial ports, and network addresses are unlikely to match your setup exactly.
- The Arduino temperature feature is not a safety certification. Treat it as an experimental status/alert feature only.
- External APIs can change. You may need to update code or configuration if a provider changes its API, pricing, or access rules.

Why this is here:
Honestly, this started as a fun personal project: I wanted a Raspberry Pi that could act like GLaDOS, complete with a local AI model, a recognizable voice, and a collection of extra bits of hardware.

It turned into a much bigger tinkering exercise involving Linux services, networking, audio, local models, Arduino hardware, and a repurposed display. I learned a lot getting it all working, and figured it was worth putting the project somewhere public in case somebody else wanted to experiment with it.

That's really the whole point of sharing it.

Have fun with it, change whatever you want, and don't feel obligated to preserve the original design. You're welcome to use, modify, fork, and build on this project. If you plan to redistribute it or rely on those permissions for a larger project, check the separate licenses for any third-party code, models, and services. The permission to reuse this project does not override the terms attached to those third-party components.

