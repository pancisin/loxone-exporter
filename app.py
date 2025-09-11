import threading, os, asyncio
from flask import Flask
from prometheus_client.metrics import MetricWrapperBase
from collector import LoxoneCollector, LoxoneState
from prometheus_client import generate_latest, CONTENT_TYPE_LATEST, CollectorRegistry, Gauge
from typing import Dict
from dotenv import load_dotenv

load_dotenv()

registry = CollectorRegistry()

app = Flask(__name__)

data_lock = threading.Lock()


def simple_gauge(name: str, documentation: str = ""):
    return Gauge("loxone_" + name, documentation, labelnames=["roomName", "control", "category"], registry=registry)


metrics: Dict[str, MetricWrapperBase] = {
    "tempActual": simple_gauge("tempActual", "Actual temperature by a sensor"),
    "activeMoodsNum": simple_gauge("activeMoodsNum", "Active mood number of the lighting controller"),
    "humidityActual": simple_gauge("humidityActual", "Current humidity by a sensor"),
    "position": simple_gauge("position", "Position of a jalousie in the room"),
    "value": simple_gauge("value"),
    "active": simple_gauge("active")
}


@app.route('/metrics')
def get_metrics():
    return generate_latest(registry), 200, {'Content-Type': CONTENT_TYPE_LATEST}


async def collector_worker():
    collector = LoxoneCollector(
        os.environ.get("LOXONE_HOST"),
        os.environ.get("LOXONE_USER"),
        os.environ.get("LOXONE_PASS"),
    )

    def handle_data_update(incoming_data: Dict[str, LoxoneState]):
        with data_lock:
            for uuid, va in incoming_data.items():
                metric_name = va.state.name
                metric = metrics[metric_name]
                if isinstance(metric, Gauge):
                    metric.labels(
                        roomName=va.get_room_name(),
                        control=va.state.control.name,
                        category=va.get_category_name()
                    ).set(va.value)

    collector.set_on_update(handle_data_update)
    collector.load_structure_file(list(metrics.keys()))

    await collector.start()


def start_background_loop(loop):
    asyncio.set_event_loop(loop)
    loop.run_until_complete(collector_worker())


if __name__ == "__main__":
    loop = asyncio.new_event_loop()
    t = threading.Thread(target=start_background_loop, args=(loop,), daemon=True)
    t.start()

    app.run(host="0.0.0.0", port=5000, debug=True)
