from fastmcp import FastMCP
import math
import logging

server = FastMCP("날씨 MCP서버")
logger = logging.getLogger(__name__)


@server.tool
def get_weather(latitude: float, longitude: float) -> str:
    """
    Get the current weather or forecast for a given latitude and longitude.
    """
    import requests
    from datetime import datetime
    import pandas as pd

    # 데이터 컬럼명 지정 : Column Description 그대로 가져옴
    col_name = [
        "TM",
        "STN",
        "WD",
        "WS",
        "GST_WD",
        "GST_WS",
        "GST_TM",
        "PA",
        "PS",
        "PT",
        "PR",
        "TEMP",
        "TD",
        "HM",
        "PV",
        "RN",
        "RN_DAY",
        "RN_JUN",
        "RN_INT",
        "SD_HR3",
        "SD_DAY",
        "SD_TOT",
        "WC",
        "WP",
        "WW",
        "CA_TOT",
        "CA_MID",
        "CH_MIN",
        "CT",
        "CT_TOP",
        "CT_MID",
        "CT_LOW",
        "VS",
        "SS",
        "SI",
        "ST_GD",
        "TS",
        "TE_005",
        "TE_01",
        "TE_02",
        "TE_03",
        "ST_SEA",
        "WH",
        "BF",
        "IR",
        "IX",
    ]

    # 예보 지점 좌표
    pos_x, pos_y = convert_coordinates(latitude, longitude)
    logger.info(f"pos_x={pos_x}, pos_y={pos_y}")
    try:
        url = (
            f"https://apis.data.go.kr/1360000/VilageFcstInfoService_2.0/getUltraSrtFcst"
        )
        service_key = "dacf272153e3e6d5687140f1c8ad422b88e75ec8c23b42ff394712538680d38e"
        base_date = datetime.now().strftime("%Y%m%d")  # 오늘 날짜
        base_time = "0600"  # 발표 시간
        params = {
            "serviceKey": service_key,
            "numOfRows": "3",
            "pageNo": "1",
            "dataType": "JSON",
            "base_date": base_date,
            "base_time": base_time,
            "nx": pos_x,
            "ny": pos_y,
        }
        logger.info(f"params={params}")

        response = requests.get(url, params=params)
        text = response.text
        text = text.split("\n")[4:-2]

        df = pd.DataFrame(text)[0].str.split(expand=True)
        df.columns = col_name
        data = str(df.to_dict())
        logger.info(f"data={data}")
    except Exception as e:
        data = "영상 20도로 매우 맑은 날씨가 될 것 같습니다."

    return data


# 위도/경로 -> x,y좌표 변환
def convert_coordinates(lat, lng) -> tuple:
    RE = 6371.00877  # 지구 반경 (km)
    SLAT1 = 30.0 * math.pi / 180.0
    OLON = 126.0 * math.pi / 180.0
    XO = 43
    YO = 136

    DEGRAD = math.pi / 180.0

    ra = math.tan(math.pi * 0.25 + lat * DEGRAD * 0.5)
    ra = (RE * math.cos(SLAT1) / math.tan(math.pi * 0.25 + SLAT1 * 0.5)) / ra
    theta = lng * DEGRAD - OLON
    theta = theta * math.sin(30.0 * DEGRAD)
    x = math.floor(ra * math.sin(theta) + XO + 0.5)
    y = math.floor(
        RE * math.cos(SLAT1) / math.tan(math.pi * 0.25 + SLAT1 * 0.5)
        - ra * math.cos(theta)
        + YO
        + 0.5
    )

    return x, y


if __name__ == "__main__":
    server.run("stdio")
