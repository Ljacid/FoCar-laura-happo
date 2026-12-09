# Lisää tarvittavat kirjastot ja hae tiedostot
import network
import time
import dht
import machine
import socket

from machine import Pin
from dht import DHT22
from umqtt.simple import MQTTClient
from funktiot import httpkoodi, liityWifiin, luoServeri, lahetaTiedot, lahetaAjoTiedot, mittaa, otaVastaanPyyntoja, LEDjaMittaa, mittaa
from focar import eteenpain, taaksepain, kaannyOikea, kaannyVasen, stop

# Ledin määritys
led = Pin("LED", Pin.OUT)

# Anturin määritys
anturi = dht.DHT22(Pin(21))
# Alkuarvojen määritys    
vanha_lampo = None
vanha_kosteus = None

# Liity Wifiin ja ilmoita yhteyden olevan ok
SSID = "raimos26"
PASSWORD = "22061996"

#Yhdistä Wi-Fi-verkkoon
wlan = network.WLAN(network.STA_IF)
wlan.active(True)
wlan.connect(SSID, PASSWORD)

#Näytä yhdistämisen tila ja odota, että yhteys muodostuu
print("Yhdistetään Wi-Fi-verkkoon...")
while not wlan.isconnected():
    time.sleep(1)

#Kun yhteys on muodostettu, näytä IP-osoite
ip = wlan.ifconfig()[0]
print("Wi-Fi-yhteys muodostettu. IP-osoite:", ip)

client = MQTTClient(
    b"picow",
    "iot.research.hamk.fi",
    keepalive=60
)

# Määritellään muuttuja
sensor = dht.DHT22(machine.Pin(21))

# Luo serveri sekä HTML-sivu
addr = socket.getaddrinfo("0.0.0.0", 80)[0][-1]
server = socket.socket()
server.bind(addr)
server.listen(1)
print("Serveri luotu.")



# Luo silmukka, joka lähettää tiedot MQTT:lle lämpötilan ja kosteuden muutosten tarkistamiseksi
while True:
    conn, addr = server.accept()
    request = conn.recv(1024).decode()
    print("Yhteys muodostettu osoitteesta: ", addr)

    if "GET /eteenpain/on" in request:
        eteenpain(1, 1, 32767)

    elif "GET /eteenpain/off" in request:
        stop()

    elif "GET /taaksepain/on" in request:
        taaksepain(0, 0, 32767)

    elif "GET /vasen" in request:
        kaannyVasen(1, 0, 32767)

    elif "GET /oikea" in request:
        kaannyOikea(0, 1, 32767)

    elif "GET /mittaa_ja_laheta" in request:
        anturi.measure()
        lampotila = anturi.temperature()
        kosteus = anturi.humidity()

        client.connect()
        client.publish(
            b"HAMK/Fo/amk1021056/lampotila",
            str(lampotila)
            )
        
        client.publish(
            b"HAMK/Fo/amk1021056/kosteus",
            str(kosteus)       
            )
        
        # Katkaise yhteys
        client.disconnect()
        
        time.sleep(1)
    
    else:
        print("Tee jotakin muuta tai lopeta.")

    html = """
        <html>
            <body>
                <h1>Pico W</h1>
                <p>IP address: """ + ip + """</p>
                <p><a href="/eteenpain/on"><button>eteenpain</button></a></p>
                <p><a href="/eteenpain/off"><button>pysahdy</button></a></p>
                <p><a href="/taaksepain/on"><button>taaksepain/on</button></a></p>
                <p><a href="/vasen/on"><button>vasen</button></a></p>
                <p><a href="/oikea/on"><button>oikea</button></a></p>
                <p><a href="/mittaa_ja_laheta/on"><button>mittaa_ja_laheta/on</button></a></p>
            </body>
        </html>
        """
    conn.send("HTTP/1.1 200 OK\r\n")
    conn.send("Content-Type: text/html\r\n\r\n")
    conn.send(html)
    conn.close()
        

# Katkaise yhteys
client.disconnect()