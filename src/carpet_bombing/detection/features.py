FEATURE_COLUMNS = [
    "packet_count",
    "byte_count",
    "unique_src_ip",
    "unique_src_port",
    "syn_count",
    "syn_ratio",
    "udp_ratio",
    "icmp_ratio",
    "mean_packet_len",
    "prefix_total_bps",
    "prefix_fanout",
    "destination_entropy",
]

TARGET_COLUMN = "label_is_victim"
