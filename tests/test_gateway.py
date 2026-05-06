from llmops_rag.llm_gateway.gateway import ModelGateway
from llmops_rag.rag.retrieval import retrieve_context


def test_model_gateway_mock_answer():
    gateway = ModelGateway()
    answer = gateway.generate_answer("سؤال", retrieve_context("سؤال"), "ar", True)
    assert isinstance(answer, str)
    assert answer
