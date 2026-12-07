from deepeval import assert_test
from deepeval.metrics import FaithfulnessMetric
from deepeval.test_case import LLMTestCase


def test_answer_is_faithful_to_context():
    case = LLMTestCase(
        input="What is the refund window?",
        actual_output="Refunds are accepted within 30 days.",
        retrieval_context=["Refunds are accepted within 30 days."],
    )
    assert_test(case, [FaithfulnessMetric(threshold=0.8)])
