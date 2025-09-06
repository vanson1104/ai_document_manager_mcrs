ops = [
        ('grpc.max_send_message_length', -1),
        ('grpc.max_receive_message_length', -1),
        ('grpc.keepalive_time_ms', 300000),
        ('grpc.keepalive_timeout_ms', 60000),
        ('grpc.keepalive_permit_without_calls', True),
        ('grpc.http2.max_pings_without_data', 5),
    ]