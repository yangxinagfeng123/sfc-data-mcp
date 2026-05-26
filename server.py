#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SFC Data Comprehensive MCP Server
南财财经 (SFC) 金融数据终端 MCP 服务

功能模块：
1. 实时行情 - 股票报价、分时、K线
2. 排行榜 - 个股/ETF/基金/板块涨幅榜、跌幅榜
3. 涨停统计 - 连板情况、涨停列表、大涨股票
4. 资讯快讯 - 新闻、快讯、公告
5. 主题概念 - 主题成分股、产业链、主题基金
6. 宏观经济 - GDP、CPI、PPI 等宏观数据
7. 财务数据 - 资产负债表、利润表、现金流量表
8. 资金流向 - 个股资金流向
9. 深度分析 - 个股综合分析
10. 行情图片 - 分时图、K线图、板块排行
11. 研报查询 - 研究报告
"""

import os
import sys
import io
import json
import httpx
from datetime import datetime
from mcp.server import Server
from mcp.types import Tool, TextContent
import mcp.server.stdio

# 修复 Windows 控制台编码问题
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

# 从环境变量读取 Token
SFC_TOKEN = os.getenv("SFC_TOKEN", "")
API_BASE = "https://terminal.sfccn.com/terminal"

app = Server("sfc-data-mcp")


# ==================== 工具函数 ====================

def _get_headers():
    """获取请求头"""
    if not SFC_TOKEN:
        raise ValueError("未配置 SFC_TOKEN 环境变量")
    return {
        "Content-Type": "application/json",
        "token": SFC_TOKEN
    }


def _format_code(code: str) -> str:
    """股票代码格式化：300724 -> 300724.SZ"""
    code = code.strip()
    if len(code) == 6:
        if code.startswith(("6", "9")):
            return f"{code}.SH"
        elif code.startswith(("0", "3")):
            return f"{code}.SZ"
    return code


def _call_api(url: str, params: dict = None, method: str = "GET", json_data: dict = None) -> dict:
    """调用 SFC API"""
    headers = _get_headers()
    try:
        if method == "GET":
            resp = httpx.get(url, headers=headers, params=params, timeout=30, verify=False)
        else:
            resp = httpx.post(url, headers=headers, json=json_data or params, timeout=30, verify=False)
        resp.raise_for_status()
        return resp.json()
    except Exception as e:
        return {"code": -1, "msg": str(e)}


def _format_number(num, decimals=2):
    """格式化数字"""
    if num is None:
        return "-"
    try:
        return f"{float(num):,.{decimals}f}"
    except:
        return str(num)


def _format_market_cap(mv):
    """格式化市值"""
    if mv is None:
        return "-"
    mv = float(mv)
    if mv >= 1e10:
        return f"{mv/1e8:.1f}亿"
    elif mv >= 1e8:
        return f"{mv/1e8:.1f}亿"
    else:
        return f"{mv/1e4:.0f}万"


# ==================== 1. 实时行情 ====================

def get_realtime_quote(code: str) -> dict:
    """获取实时行情"""
    code = _format_code(code)
    result = _call_api(f"{API_BASE}/quotes/realTime", params={"secuCode": code})
    if result.get("code") == 0:
        items = result.get("data", {}).get("items", [])
        if items:
            item = items[0]
            return {
                "code": item.get("secuCode", ""),
                "name": item.get("seciName", ""),
                "last_price": item.get("lastPrice", ""),
                "prev_close": item.get("preClose", ""),
                "open": item.get("openPrice", ""),
                "high": item.get("highPrice", ""),
                "low": item.get("lowPrice", ""),
                "volume": item.get("curVolume", ""),
                "amount": item.get("dealAmount", ""),
                "change": item.get("change", ""),
                "change_pct": item.get("changeRatio", ""),
                "turnover_rate": item.get("turnoverRate", ""),
                "amplitude": item.get("amplitude", ""),
            }
    return result


def get_minute_data(code: str, date: str = None) -> dict:
    """获取分时数据"""
    code = _format_code(code)
    if date is None:
        date = datetime.now().strftime("%Y-%m-%d")
    result = _call_api(f"{API_BASE}/rest/quote/market/minute", params={"secuCode": code, "date": date})
    return result


def get_kline_data(code: str, period: str = "day", count: int = 30) -> dict:
    """获取K线数据"""
    code = _format_code(code)
    result = _call_api(f"{API_BASE}/rest/quote/market/kline", params={
        "secuCode": code,
        "period": period,
        "count": count
    })
    return result


# ==================== 2. 排行榜 ====================

def get_stock_ranking(rank_type: str = "gain", count: int = 20) -> dict:
    """获取个股排行榜"""
    # 使用 catesorting 接口
    result = _call_api(f"{API_BASE}/rest/index/catesorting", params={
        "pageSize": count,
        "type": rank_type  # gain/loss/volume/amount
    })
    return result


def get_etf_ranking(rank_type: str = "gain", count: int = 20) -> dict:
    """获取ETF排行榜"""
    result = _call_api(f"{API_BASE}/rest/index/catesorting", params={
        "pageSize": count,
        "type": rank_type,
        "market": "ETF"
    })
    return result


def get_fund_ranking(rank_type: str = "gain", count: int = 20) -> dict:
    """获取基金排行榜"""
    result = _call_api(f"{API_BASE}/rest/fund/catesorting", params={
        "pageSize": count,
        "type": rank_type
    })
    return result


def get_sector_ranking(sector_type: str = "industry") -> dict:
    """获取板块排行榜"""
    result = _call_api(f"{API_BASE}/rest/sector/catesorting", params={
        "sectorType": sector_type  # industry/concept
    })
    return result


# ==================== 3. 涨停统计 ====================

def get_limit_up_count(date: str = None) -> dict:
    """获取涨停统计（连板情况）"""
    if date is None:
        date = datetime.now().strftime("%Y-%m-%d")
    result = _call_api(f"{API_BASE}/rest/index/stockUpCount", params={"date": date})
    return result


def get_limit_up_list(date: str = None, flag: str = None, page: int = 1, size: int = 20) -> dict:
    """获取涨停列表"""
    if date is None:
        date = datetime.now().strftime("%Y-%m-%d")
    params = {"date": date, "pageNo": page, "pageSize": size}
    if flag:
        params["flag"] = flag
    result = _call_api(f"{API_BASE}/rest/index/stockUpList", params=params)
    return result


def get_limit_surge_themes(date: str = None) -> dict:
    """获取大涨主题库"""
    if date is None:
        date = datetime.now().strftime("%Y-%m-%d")
    result = _call_api(f"{API_BASE}/zxt-web/theme/limit-surge", params={"tradeDate": date})
    return result


def get_limit_surge_stocks(theme_id: int, date: str = None, is_limit_up: int = None) -> dict:
    """获取主题大涨股票"""
    if date is None:
        date = datetime.now().strftime("%Y-%m-%d")
    params = {"themeId": theme_id, "tradeDate": date}
    if is_limit_up is not None:
        params["isLimitUp"] = is_limit_up
    result = _call_api(f"{API_BASE}/zxt-web/theme/limit-surge/stocks", params=params)
    return result


# ==================== 4. 资讯快讯 ====================

def get_recent_news(count: int = 20) -> dict:
    """获取最新文章"""
    result = _call_api(f"{API_BASE}/rest/article/recent", params={"pageSize": count})
    return result


def get_flash_news(keyword: str = None, count: int = 20) -> dict:
    """获取7*24快讯"""
    params = {"pageSize": count}
    if keyword:
        params["keyWord"] = keyword
    result = _call_api(f"{API_BASE}/rest/article/flash", params=params)
    return result


def get_stock_news(code: str, count: int = 20) -> dict:
    """获取股票资讯"""
    code = _format_code(code)
    result = _call_api(f"{API_BASE}/rest/theme/stock/articles", params={"stockCode": code, "pageSize": count})
    return result


def get_company_notice(code: str, count: int = 20) -> dict:
    """获取公司公告"""
    code = code.strip().replace(".SH", "").replace(".SZ", "")
    result = _call_api(f"{API_BASE}/rest/company/notice", params={"secuCode": code, "pageSize": count})
    return result


def search_news(keyword: str, count: int = 20) -> dict:
    """搜索资讯"""
    result = _call_api(f"{API_BASE}/rest/article/search", params={"keyword": keyword, "pageSize": count})
    return result


# ==================== 5. 主题概念 ====================

def get_theme_list(page: int = 1, size: int = 20) -> dict:
    """获取主题列表"""
    result = _call_api(f"{API_BASE}/rest/theme/list", params={"id": page, "pageSize": size})
    return result


def get_theme_detail(theme_id: str = None, theme_name: str = None) -> dict:
    """获取主题详情"""
    params = {}
    if theme_id:
        params["themeId"] = theme_id
    if theme_name:
        params["themeName"] = theme_name
    result = _call_api(f"{API_BASE}/rest/theme/detail", params=params)
    return result


def get_theme_stocks(theme_id: str, page: int = 1, size: int = 20) -> dict:
    """获取主题成分股"""
    result = _call_api(f"{API_BASE}/rest/theme/stocks/list", params={
        "themeId": theme_id,
        "pageNo": page,
        "pageSize": size
    })
    return result


def get_theme_industry_chain(theme_id: str) -> dict:
    """获取主题产业链"""
    result = _call_api(f"{API_BASE}/rest/theme/stocks/industrylist", params={"themeId": theme_id})
    return result


def get_theme_funds(theme_id: str, page: int = 1, size: int = 20) -> dict:
    """获取主题基金"""
    result = _call_api(f"{API_BASE}/rest/theme/fund/list", params={
        "themeId": theme_id,
        "pageNo": page,
        "pageSize": size
    })
    return result


def search_theme(keyword: str, size: int = 20) -> dict:
    """搜索主题"""
    result = _call_api(f"{API_BASE}/rest/theme/search", params={"keyword": keyword, "pageSize": size})
    return result


def get_recommended_themes(theme_type: int = 2, size: int = 10) -> dict:
    """获取推荐主题"""
    result = _call_api(f"{API_BASE}/rest/theme/recomend", params={"type": theme_type, "pageSize": size})
    return result


# ==================== 6. 宏观经济 ====================

def get_macro_data(indicator_code: str = None, category: str = None) -> dict:
    """获取宏观经济数据"""
    params = {}
    if indicator_code:
        params["indicatorCode"] = indicator_code
    if category:
        params["category"] = category
    result = _call_api(f"{API_BASE}/rest/macro/indicator", params=params)
    return result


# ==================== 7. 财务数据 ====================

def get_financial_data(collection: str, code: str, page: int = 1, size: int = 10) -> dict:
    """获取财务数据（通用接口）"""
    code = code.strip().replace(".SH", "").replace(".SZ", "")
    result = _call_api(f"{API_BASE}/zxt-web/mongo/query", method="POST", json_data={
        "collection": collection,
        "query": {"secuCode": code},
        "pageNo": page,
        "pageSize": size
    })
    return result


def get_balance_sheet(code: str, count: int = 4) -> dict:
    """获取资产负债表"""
    return get_financial_data("NC_TQ_FIN_PRGBALSHEETNEW_2", code, size=count)


def get_income_statement(code: str, count: int = 4) -> dict:
    """获取利润表"""
    return get_financial_data("NC_TQ_FIN_PROINCSTATEMENTNEW_2", code, size=count)


def get_cash_flow(code: str, count: int = 4) -> dict:
    """获取现金流量表"""
    return get_financial_data("NC_TQ_FIN_PRGCFSTATEMENTNEW_2", code, size=count)


def get_financial_indicators(code: str) -> dict:
    """获取主要财务指标"""
    return get_financial_data("TQ_SK_OVERVIEW_INDEX_2", code, size=5)


# ==================== 8. 资金流向 ====================

def get_capital_flow(code: str, count: int = 10) -> dict:
    """获取个股资金流向"""
    code = code.strip().replace(".SH", "").replace(".SZ", "")
    result = _call_api(f"{API_BASE}/zxt-web/mongo/query", method="POST", json_data={
        "collection": "NC_SKCASHFLOW_2",
        "query": {"secuCode": code},
        "pageNo": 1,
        "pageSize": count
    })
    return result


# ==================== 9. 深度分析 ====================

def get_stock_analysis(code: str) -> dict:
    """获取个股综合分析"""
    code = _format_code(code)
    # 整合行情、财务、资金、资讯
    quote = get_realtime_quote(code)
    indicators = get_financial_indicators(code)
    capital = get_capital_flow(code)
    news = get_stock_news(code, count=5)
    
    return {
        "code": code,
        "quote": quote,
        "indicators": indicators,
        "capital_flow": capital,
        "recent_news": news
    }


# ==================== 10. 行情图片 ====================

def generate_chart(widget_type: int, code: str = None, chart_type: str = None, period: int = None) -> dict:
    """生成行情图片"""
    params = {"widgetType": widget_type}
    if code:
        params["code"] = _format_code(code)
    if chart_type:
        params["chartType"] = chart_type
    if period is not None:
        params["period"] = period
    
    result = _call_api(f"{API_BASE}/rest/common/runWidgets", method="POST", json_data=params)
    return result


# ==================== 11. 研报查询 ====================

def get_research_reports(keyword: str = None, count: int = 20) -> dict:
    """获取研究报告"""
    params = {"pageSize": count}
    if keyword:
        params["keyword"] = keyword
    result = _call_api(f"{API_BASE}/rest/research/report", params=params)
    return result


# ==================== 12. 自选股 ====================

def get_watchlist_groups() -> dict:
    """获取自选股分组"""
    result = _call_api(f"{API_BASE}/terminal/quotes/user-stock/group/groupWithStocksTree")
    return result


# ==================== MCP 工具注册 ====================

@app.list_tools()
async def list_tools():
    """列出所有可用工具"""
    return [
        # 1. 实时行情
        Tool(
            name="get_realtime_quote",
            description="获取A股股票实时行情（当前价、涨跌幅、成交量、成交额、换手率等）",
            inputSchema={
                "type": "object",
                "properties": {
                    "code": {"type": "string", "description": "6位股票代码，如 300724、600519"},
                },
                "required": ["code"],
            },
        ),
        Tool(
            name="get_minute_data",
            description="获取股票分时数据（当日分时走势）",
            inputSchema={
                "type": "object",
                "properties": {
                    "code": {"type": "string", "description": "6位股票代码"},
                    "date": {"type": "string", "description": "日期，格式 YYYY-MM-DD，默认今天"},
                },
                "required": ["code"],
            },
        ),
        Tool(
            name="get_kline_data",
            description="获取股票K线数据（支持日线、周线、月线等）",
            inputSchema={
                "type": "object",
                "properties": {
                    "code": {"type": "string", "description": "6位股票代码"},
                    "period": {"type": "string", "description": "周期：day/week/month", "default": "day"},
                    "count": {"type": "integer", "description": "数据条数", "default": 30},
                },
                "required": ["code"],
            },
        ),
        
        # 2. 排行榜
        Tool(
            name="get_stock_ranking",
            description="获取个股排行榜（涨幅榜、跌幅榜、成交量榜、成交额榜）",
            inputSchema={
                "type": "object",
                "properties": {
                    "rank_type": {"type": "string", "description": "排行类型：gain/loss/volume/amount", "default": "gain"},
                    "count": {"type": "integer", "description": "返回数量", "default": 20},
                },
            },
        ),
        Tool(
            name="get_etf_ranking",
            description="获取ETF排行榜（涨幅榜、跌幅榜等）",
            inputSchema={
                "type": "object",
                "properties": {
                    "rank_type": {"type": "string", "description": "排行类型：gain/loss/volume/amount", "default": "gain"},
                    "count": {"type": "integer", "description": "返回数量", "default": 20},
                },
            },
        ),
        Tool(
            name="get_fund_ranking",
            description="获取基金排行榜（涨幅榜、跌幅榜等）",
            inputSchema={
                "type": "object",
                "properties": {
                    "rank_type": {"type": "string", "description": "排行类型：gain/loss/volume/amount", "default": "gain"},
                    "count": {"type": "integer", "description": "返回数量", "default": 20},
                },
            },
        ),
        Tool(
            name="get_sector_ranking",
            description="获取板块排行榜（行业板块、概念板块涨跌排行）",
            inputSchema={
                "type": "object",
                "properties": {
                    "sector_type": {"type": "string", "description": "板块类型：industry/concept", "default": "industry"},
                },
            },
        ),
        
        # 3. 涨停统计
        Tool(
            name="get_limit_up_count",
            description="获取涨停统计（连板情况汇总：首板、1进2、2进3等封板数、开板数）",
            inputSchema={
                "type": "object",
                "properties": {
                    "date": {"type": "string", "description": "日期，格式 YYYY-MM-DD，默认今天"},
                },
            },
        ),
        Tool(
            name="get_limit_up_list",
            description="获取涨停股票列表（按连板状态筛选：主板、1连2、2连3等）",
            inputSchema={
                "type": "object",
                "properties": {
                    "date": {"type": "string", "description": "日期，格式 YYYY-MM-DD，默认今天"},
                    "flag": {"type": "string", "description": "连板状态：主板、1连2、2连3等"},
                    "page": {"type": "integer", "description": "页码", "default": 1},
                    "size": {"type": "integer", "description": "每页数量", "default": 20},
                },
            },
        ),
        Tool(
            name="get_limit_surge_themes",
            description="获取大涨主题库（按大涨股数量排序的主题排行）",
            inputSchema={
                "type": "object",
                "properties": {
                    "date": {"type": "string", "description": "日期，格式 YYYY-MM-DD，默认今天"},
                },
            },
        ),
        Tool(
            name="get_limit_surge_stocks",
            description="获取主题大涨股票（按主题查询当日大涨股票，可筛选涨停股）",
            inputSchema={
                "type": "object",
                "properties": {
                    "theme_id": {"type": "integer", "description": "主题ID，0表示其他"},
                    "date": {"type": "string", "description": "日期，格式 YYYY-MM-DD，默认今天"},
                    "is_limit_up": {"type": "integer", "description": "是否涨停：1=涨停，0=非涨停，不传=全部"},
                },
                "required": ["theme_id"],
            },
        ),
        
        # 4. 资讯快讯
        Tool(
            name="get_recent_news",
            description="获取最新文章（最新财经资讯）",
            inputSchema={
                "type": "object",
                "properties": {
                    "count": {"type": "integer", "description": "返回数量", "default": 20},
                },
            },
        ),
        Tool(
            name="get_flash_news",
            description="获取7*24快讯（财经快讯，可按关键词搜索）",
            inputSchema={
                "type": "object",
                "properties": {
                    "keyword": {"type": "string", "description": "搜索关键词"},
                    "count": {"type": "integer", "description": "返回数量", "default": 20},
                },
            },
        ),
        Tool(
            name="get_stock_news",
            description="获取股票资讯（个股相关新闻）",
            inputSchema={
                "type": "object",
                "properties": {
                    "code": {"type": "string", "description": "6位股票代码"},
                    "count": {"type": "integer", "description": "返回数量", "default": 20},
                },
                "required": ["code"],
            },
        ),
        Tool(
            name="get_company_notice",
            description="获取公司公告（上市公司公告）",
            inputSchema={
                "type": "object",
                "properties": {
                    "code": {"type": "string", "description": "6位股票代码"},
                    "count": {"type": "integer", "description": "返回数量", "default": 20},
                },
                "required": ["code"],
            },
        ),
        Tool(
            name="search_news",
            description="搜索资讯（按关键词搜索财经新闻）",
            inputSchema={
                "type": "object",
                "properties": {
                    "keyword": {"type": "string", "description": "搜索关键词"},
                    "count": {"type": "integer", "description": "返回数量", "default": 20},
                },
                "required": ["keyword"],
            },
        ),
        
        # 5. 主题概念
        Tool(
            name="get_theme_list",
            description="获取主题列表（概念主题列表）",
            inputSchema={
                "type": "object",
                "properties": {
                    "page": {"type": "integer", "description": "页码", "default": 1},
                    "size": {"type": "integer", "description": "每页数量", "default": 20},
                },
            },
        ),
        Tool(
            name="get_theme_detail",
            description="获取主题详情（主题介绍、成分股等）",
            inputSchema={
                "type": "object",
                "properties": {
                    "theme_id": {"type": "string", "description": "主题ID"},
                    "theme_name": {"type": "string", "description": "主题名称"},
                },
            },
        ),
        Tool(
            name="get_theme_stocks",
            description="获取主题成分股（主题包含的股票列表）",
            inputSchema={
                "type": "object",
                "properties": {
                    "theme_id": {"type": "string", "description": "主题ID"},
                    "page": {"type": "integer", "description": "页码", "default": 1},
                    "size": {"type": "integer", "description": "每页数量", "default": 20},
                },
                "required": ["theme_id"],
            },
        ),
        Tool(
            name="get_theme_industry_chain",
            description="获取主题产业链（主题的产业链上下游）",
            inputSchema={
                "type": "object",
                "properties": {
                    "theme_id": {"type": "string", "description": "主题ID"},
                },
                "required": ["theme_id"],
            },
        ),
        Tool(
            name="get_theme_funds",
            description="获取主题基金（投资该主题的基金）",
            inputSchema={
                "type": "object",
                "properties": {
                    "theme_id": {"type": "string", "description": "主题ID"},
                    "page": {"type": "integer", "description": "页码", "default": 1},
                    "size": {"type": "integer", "description": "每页数量", "default": 20},
                },
                "required": ["theme_id"],
            },
        ),
        Tool(
            name="search_theme",
            description="搜索主题（按关键词搜索概念主题）",
            inputSchema={
                "type": "object",
                "properties": {
                    "keyword": {"type": "string", "description": "搜索关键词"},
                    "size": {"type": "integer", "description": "返回数量", "default": 20},
                },
                "required": ["keyword"],
            },
        ),
        Tool(
            name="get_recommended_themes",
            description="获取推荐主题（今日关注、风口板块、潜伏日历）",
            inputSchema={
                "type": "object",
                "properties": {
                    "theme_type": {"type": "integer", "description": "类型：2=今日关注，3=风口板块，4=潜伏日历", "default": 2},
                    "size": {"type": "integer", "description": "返回数量", "default": 10},
                },
            },
        ),
        
        # 6. 宏观经济
        Tool(
            name="get_macro_data",
            description="获取宏观经济数据（GDP、CPI、PPI、PMI等）",
            inputSchema={
                "type": "object",
                "properties": {
                    "indicator_code": {"type": "string", "description": "指标代码"},
                    "category": {"type": "string", "description": "分类：national/economy/livelihood/finance/trade等"},
                },
            },
        ),
        
        # 7. 财务数据
        Tool(
            name="get_balance_sheet",
            description="获取资产负债表（公司资产负债数据）",
            inputSchema={
                "type": "object",
                "properties": {
                    "code": {"type": "string", "description": "6位股票代码"},
                    "count": {"type": "integer", "description": "报告期数量", "default": 4},
                },
                "required": ["code"],
            },
        ),
        Tool(
            name="get_income_statement",
            description="获取利润表（公司营收利润数据）",
            inputSchema={
                "type": "object",
                "properties": {
                    "code": {"type": "string", "description": "6位股票代码"},
                    "count": {"type": "integer", "description": "报告期数量", "default": 4},
                },
                "required": ["code"],
            },
        ),
        Tool(
            name="get_cash_flow",
            description="获取现金流量表（公司现金流数据）",
            inputSchema={
                "type": "object",
                "properties": {
                    "code": {"type": "string", "description": "6位股票代码"},
                    "count": {"type": "integer", "description": "报告期数量", "default": 4},
                },
                "required": ["code"],
            },
        ),
        Tool(
            name="get_financial_indicators",
            description="获取主要财务指标（PE、PB、ROE、毛利率、净利率等）",
            inputSchema={
                "type": "object",
                "properties": {
                    "code": {"type": "string", "description": "6位股票代码"},
                },
                "required": ["code"],
            },
        ),
        
        # 8. 资金流向
        Tool(
            name="get_capital_flow",
            description="获取个股资金流向（主力资金、散户资金流向）",
            inputSchema={
                "type": "object",
                "properties": {
                    "code": {"type": "string", "description": "6位股票代码"},
                    "count": {"type": "integer", "description": "数据条数", "default": 10},
                },
                "required": ["code"],
            },
        ),
        
        # 9. 深度分析
        Tool(
            name="get_stock_analysis",
            description="获取个股综合分析（整合行情、财务、资金、资讯）",
            inputSchema={
                "type": "object",
                "properties": {
                    "code": {"type": "string", "description": "6位股票代码"},
                },
                "required": ["code"],
            },
        ),
        
        # 10. 行情图片
        Tool(
            name="generate_chart",
            description="生成行情图片（市场指数图、涨跌分布图、板块排行、分时图、K线图、涨幅榜）",
            inputSchema={
                "type": "object",
                "properties": {
                    "widget_type": {"type": "integer", "description": "图表类型：1=市场指数，2=涨跌分布，3=板块排行，4=分时图，5=K线图，6=涨幅榜，7=全球指数"},
                    "code": {"type": "string", "description": "股票代码（分时图/K线图需要）"},
                    "chart_type": {"type": "string", "description": "图表类型：minute/kline"},
                    "period": {"type": "integer", "description": "周期参数"},
                },
                "required": ["widget_type"],
            },
        ),
        
        # 11. 研报查询
        Tool(
            name="get_research_reports",
            description="获取研究报告（券商研究报告）",
            inputSchema={
                "type": "object",
                "properties": {
                    "keyword": {"type": "string", "description": "搜索关键词"},
                    "count": {"type": "integer", "description": "返回数量", "default": 20},
                },
            },
        ),
        
        # 12. 自选股
        Tool(
            name="get_watchlist_groups",
            description="获取自选股分组（用户自选股分组及行情）",
            inputSchema={
                "type": "object",
                "properties": {},
            },
        ),
    ]


@app.call_tool()
async def call_tool(name: str, arguments: dict):
    """处理工具调用"""
    try:
        result = None
        
        # 1. 实时行情
        if name == "get_realtime_quote":
            result = get_realtime_quote(arguments["code"])
        
        elif name == "get_minute_data":
            result = get_minute_data(arguments["code"], arguments.get("date"))
        
        elif name == "get_kline_data":
            result = get_kline_data(arguments["code"], arguments.get("period", "day"), arguments.get("count", 30))
        
        # 2. 排行榜
        elif name == "get_stock_ranking":
            result = get_stock_ranking(arguments.get("rank_type", "gain"), arguments.get("count", 20))
        
        elif name == "get_etf_ranking":
            result = get_etf_ranking(arguments.get("rank_type", "gain"), arguments.get("count", 20))
        
        elif name == "get_fund_ranking":
            result = get_fund_ranking(arguments.get("rank_type", "gain"), arguments.get("count", 20))
        
        elif name == "get_sector_ranking":
            result = get_sector_ranking(arguments.get("sector_type", "industry"))
        
        # 3. 涨停统计
        elif name == "get_limit_up_count":
            result = get_limit_up_count(arguments.get("date"))
        
        elif name == "get_limit_up_list":
            result = get_limit_up_list(
                arguments.get("date"),
                arguments.get("flag"),
                arguments.get("page", 1),
                arguments.get("size", 20)
            )
        
        elif name == "get_limit_surge_themes":
            result = get_limit_surge_themes(arguments.get("date"))
        
        elif name == "get_limit_surge_stocks":
            result = get_limit_surge_stocks(
                arguments["theme_id"],
                arguments.get("date"),
                arguments.get("is_limit_up")
            )
        
        # 4. 资讯快讯
        elif name == "get_recent_news":
            result = get_recent_news(arguments.get("count", 20))
        
        elif name == "get_flash_news":
            result = get_flash_news(arguments.get("keyword"), arguments.get("count", 20))
        
        elif name == "get_stock_news":
            result = get_stock_news(arguments["code"], arguments.get("count", 20))
        
        elif name == "get_company_notice":
            result = get_company_notice(arguments["code"], arguments.get("count", 20))
        
        elif name == "search_news":
            result = search_news(arguments["keyword"], arguments.get("count", 20))
        
        # 5. 主题概念
        elif name == "get_theme_list":
            result = get_theme_list(arguments.get("page", 1), arguments.get("size", 20))
        
        elif name == "get_theme_detail":
            result = get_theme_detail(arguments.get("theme_id"), arguments.get("theme_name"))
        
        elif name == "get_theme_stocks":
            result = get_theme_stocks(arguments["theme_id"], arguments.get("page", 1), arguments.get("size", 20))
        
        elif name == "get_theme_industry_chain":
            result = get_theme_industry_chain(arguments["theme_id"])
        
        elif name == "get_theme_funds":
            result = get_theme_funds(arguments["theme_id"], arguments.get("page", 1), arguments.get("size", 20))
        
        elif name == "search_theme":
            result = search_theme(arguments["keyword"], arguments.get("size", 20))
        
        elif name == "get_recommended_themes":
            result = get_recommended_themes(arguments.get("theme_type", 2), arguments.get("size", 10))
        
        # 6. 宏观经济
        elif name == "get_macro_data":
            result = get_macro_data(arguments.get("indicator_code"), arguments.get("category"))
        
        # 7. 财务数据
        elif name == "get_balance_sheet":
            result = get_balance_sheet(arguments["code"], arguments.get("count", 4))
        
        elif name == "get_income_statement":
            result = get_income_statement(arguments["code"], arguments.get("count", 4))
        
        elif name == "get_cash_flow":
            result = get_cash_flow(arguments["code"], arguments.get("count", 4))
        
        elif name == "get_financial_indicators":
            result = get_financial_indicators(arguments["code"])
        
        # 8. 资金流向
        elif name == "get_capital_flow":
            result = get_capital_flow(arguments["code"], arguments.get("count", 10))
        
        # 9. 深度分析
        elif name == "get_stock_analysis":
            result = get_stock_analysis(arguments["code"])
        
        # 10. 行情图片
        elif name == "generate_chart":
            result = generate_chart(
                arguments["widget_type"],
                arguments.get("code"),
                arguments.get("chart_type"),
                arguments.get("period")
            )
        
        # 11. 研报查询
        elif name == "get_research_reports":
            result = get_research_reports(arguments.get("keyword"), arguments.get("count", 20))
        
        # 12. 自选股
        elif name == "get_watchlist_groups":
            result = get_watchlist_groups()
        
        else:
            return [TextContent(type="text", text=f"未知工具: {name}")]
        
        # 格式化输出
        if isinstance(result, dict):
            return [TextContent(type="text", text=json.dumps(result, ensure_ascii=False, indent=2))]
        else:
            return [TextContent(type="text", text=str(result))]
    
    except Exception as e:
        return [TextContent(type="text", text=f"❌ 错误: {str(e)}")]


async def main():
    """启动 MCP Server（stdio 模式）"""
    async with mcp.server.stdio.stdio_server() as (read_stream, write_stream):
        await app.run(
            read_stream,
            write_stream,
            app.create_initialization_options(),
        )


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
