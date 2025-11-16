from langchain_core.prompts import PromptTemplate
from langchain.output_parsers import PydanticOutputParser
from langchain_core.output_parsers import StrOutputParser
from pydantic import SecretStr
from langchain_core.runnables import (
    RunnableLambda,
    RunnableParallel,
    RunnablePassthrough,
)
from langchain_openai import AzureChatOpenAI, ChatOpenAI
from langchain.prompts import PromptTemplate
from langchain.callbacks.base import BaseCallbackHandler
import os
from operator import itemgetter
import logging

logger = logging.getLogger(__name__)


class StopOnResultsCallback(BaseCallbackHandler):
    def on_tool_end(self, output: str, **kwargs) -> None:
        if '"results"' in output:
            raise KeyboardInterrupt("Results found, stopping execution")


def get_openai_client() -> ChatOpenAI:
    # AZURE_OPENAI_ENDPOINT로 등록하면 이 값이 환경변수에 작용해, openai에 입력되어 버림
    # base_ur과 azure_openai_endpoint는 한가지만 입력되어야함
    return ChatOpenAI(model=os.getenv("OPENAI_MODEL", "gpt-3.5-turbo"), temperature=0)


class OpenAiClient:

    def __init__(
        self, prompt_template: PromptTemplate, output_parser: "JsonOutputParser"
    ):

        # AZURE_OPENAI_ENDPOINT로 등록하면 이 값이 환경변수에 작용해, openai에 입력되어 버림
        # base_ur과 azure_openai_endpoint는 한가지만 입력되어야함
        self._llm = get_openai_client()

        self.qa_chain = (
            prompt_template
            | self._llm
            | RunnableLambda(lambda x: (print(x), x)[1])
            | StrOutputParser()
        )

        logger.info("AzureChatOpenAI initialized")

    @property
    def llm(self):
        return self._llm

    @property
    def chain(self):
        return self.qa_chain

    def invoke(self, **kwargs) -> str:
        return self.qa_chain.invoke(input=kwargs)
