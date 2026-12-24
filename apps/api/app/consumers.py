from app.features.identity.consumers import sign_in_code_consumer
from app.shared.consumers import Consumers

CONSUMERS = Consumers([sign_in_code_consumer()])
