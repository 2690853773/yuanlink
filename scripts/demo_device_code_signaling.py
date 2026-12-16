from shared.protocol.session import ControlledHost, Controller, SignalingServer


def main() -> None:
    server = SignalingServer()
    controlled_host = ControlledHost(server, answer_prefix="demo-answer:")
    controlled_host.start()
    controller = Controller(server)

    print("设备码:", controlled_host.device_code)
    print("在线状态:", controller.query(controlled_host.device_code))
    session = controller.connect(controlled_host.device_code, "demo-offer")
    print("会话已建立:", session.established)
    print("answer:", session.answer_sdp)


if __name__ == "__main__":
    main()
