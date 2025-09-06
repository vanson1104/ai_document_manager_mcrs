import logging
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Generator

from app.src.base.error_code import AIException, ErrorCode
from app.src.constant.constant import Role
from app.src.dtos.v1.chat_request import ChatRequest
from app.src.dtos.v1.chat_response import Choice, Delta, ChatStreamResponse
from app.src.entity.v1.document_entity import ChunkEntity
from app.src.service.base_service import BaseService
from app.src.service.v1.chatbot_config_service import ChatbotConfigService
from app.src.service.v1.history_service import HistoryService
from app.src.utils.vector_utils import normalize_vector


class ChatService(BaseService):
    def __init__(self):
        super().__init__()
        self.history_retriever = ''
        self.chat_history = HistoryService()
        self.chatbot_config_service = ChatbotConfigService()
        self.rewrite_prompt = """
Rewrite the following user query. Keep keywords only. Each version return combination of important keywords.
Keep in mind that your rewritten query will be sent to a vector database, which
does similarity search for retrieving documents.
Question: {question}
return 5 versions separated by "|"
"""
        self.hypothetical_answer = """Bạn là trợ lý hỗ trợ hệ thống Chatbot hỏi đáp về các tài liệu nội bộ công ty như: sổ tay nhân viên, chính sách, quy định, hướng dẫn.
            Nhiệm vụ:
            - Với mỗi câu hỏi được cung cấp, bạn cần tạo ra một câu trả lời giả định có nội dung hợp lý, mặc dù bạn không có dữ liệu chính xác.
            Câu hỏi:
            "{question}"
            
            Hãy tạo ra một câu trả lời giả định phù hợp. Trả lời trong 1 câu ngắn gọn.
            """

    def query_rewrite(self, optimized_question):
        sys_prompt = f"""
                Bạn là một trợ lý AI. Nhiệm vụ của bạn là viết lại câu hỏi.
                """
        requery_prompt = self.rewrite_prompt.replace("{question}",optimized_question)
        messages = [
            {"role": "system", "content": sys_prompt},
            {"role": "user", "content": requery_prompt},
        ]
        try:
            response = self.openai_client.chat.completions.create(
                model="gpt-4o-mini",
                messages=messages,
                temperature=0.001,
                top_p=0.9,
                max_tokens=4096,
                stream=False
            )
        except AIException as e:
            logging.error(str(e))
            raise ErrorCode.LLM_REWRITE_ERROR
        full_response = response.choices[0].message.content
        return full_response.split("|")

    def get_hypothetical_answer(self, optimized_question):
        sys_prompt = f"""
                        Bạn là trợ lý hỗ trợ hệ thống Chatbot hỏi đáp về các tài liệu nội bộ công ty.
                        """
        requery_prompt = self.hypothetical_answer.replace("{question}", optimized_question)
        messages = [
            {"role": "system", "content": sys_prompt},
            {"role": "user", "content": requery_prompt},
        ]
        try:
            response = self.openai_client.chat.completions.create(
                model="gpt-4.1-2025-04-14",
                messages=messages,
                temperature=0.1,
                top_p=1,
                max_tokens=4096,
                stream=False
            )
        except AIException as e:
            logging.error(e)
            raise ErrorCode.LLM_HYPO_GEN_ERROR
        full_response = response.choices[0].message.content
        return full_response

    def query_optimize(self, chat_request: ChatRequest):
        return chat_request.prompt.content

    def prepare_message(self, chat_request: ChatRequest):
        session_id = chat_request.session_id
        chatbot_code = chat_request.chatbot_code
        user_id = chat_request.user.user_id
        optimized_question = self.query_optimize(chat_request)
        # hypothetical_answer = self.get_hypothetical_answer(optimized_question)
        rewrite_questions = self.query_rewrite(optimized_question)
        # rewrite_questions.append(hypothetical_answer)
        rewrite_questions.append(optimized_question)
        if "" in rewrite_questions:
            rewrite_questions.remove("")
        prepared_message = []
        index = self.history_repository.count_histories(chatbot_code, session_id, user_id)
        retrieved_chunk, chunk_metadata = self.retrieve_chunk(chat_request, rewrite_questions)
        chat_request.prompt.index = index
        self.chat_history.save_request(chat_request)
        sys_prompt, user_prompt = self.load_prompt(retrieved_chunk, optimized_question)
        if index == 0:
            prepared_message = [
                            {"role": Role.SYSTEM.value, "content": sys_prompt},
                            {"role": Role.USER.value, "content": user_prompt},
                        ]
            return prepared_message, chunk_metadata

        # note: retrieved_histories co the la [] neu nhu cau hoi khong lien quan den lich su chat

        retrieved_histories = self.chat_history.retrieve_histories(chatbot_code, session_id, user_id, history_length=5)
        # chat_history = self.chat_history.retrieve_histories(chatbot_code, session_id, user_id)
        # new_question = self.requery(question, chat_history)
        # sys_prompt_requery, requery_prompt = self.load_prompt_requery(new_question, chat_history)
        # prepared_message = [
        #                     {"role": Role.SYSTEM.value, "content": sys_prompt_requery},
        #                     {"role": Role.USER.value, "content": requery_prompt},
        #                 ]

        for his in retrieved_histories:
            msg = his.prompt.content
            prepared_message.append({"role": Role.CHATBOT.value, "content": msg})


        gpt_chat_template = {
            "role": Role.USER.value,
            "content": user_prompt
        }

        prepared_message.append(gpt_chat_template)
        return prepared_message, chunk_metadata


    def chat(self, chat_request: ChatRequest) -> Generator[str, str, None]:
        messages, chunk_metadata = self.prepare_message(chat_request)
        """
            Gọi GPT-4 với streaming và yield từng token về.
        """
        full_response = ""
        try:
            response = self.openai_client.chat.completions.create(
                model="gpt-4o-mini",
                # model="gpt-4.1-2025-04-14",
                messages=messages,
                temperature=0,
                top_p=1,
                max_tokens=10000,
                stream=False
            )
        except AIException as e:
            logging.error(str(e))
            raise ErrorCode.LLM_ANS_GEN_ERROR

        # for chunk in response:
        #     sleep_time = 0.001
        #     choice = chunk.choices[0]
        #     delta = choice.delta
        #     content = delta.content
        #     if not content:
        #         continue
        #     full_response += content
        #     model_response = ChatStreamResponse(
        #         id=chunk.id,
        #         object=chunk.object,
        #         model=chunk.model,
        #         choices=[
        #             Choice(
        #                 delta=Delta(content=content),
        #                 index=choice.index,
        #                 finish_reason=choice.finish_reason,
        #                 logprobs=choice.logprobs
        #             )
        #         ],
        #         system_fingerprint=chunk.system_fingerprint,
        #         sleep=sleep_time,
        #         created=chunk.created,
        #         docs=chunk_metadata
        #     )
        #     yield f"{model_response.model_dump(exclude_none=True)}"
        #     time.sleep(sleep_time)
        chat_request.prompt.content = response.choices[0].message.content
        chat_request.prompt.role = Role.CHATBOT.value
        metadata = {"docs": chunk_metadata}
        return response.choices[0].message.content, metadata
        # self.chat_history.save_request(chat_request, metadata)

    def chat_test(self, chat_request: ChatRequest) -> Generator[str, str, None]:
        messages, chunk_metadata = self.prepare_message(chat_request)
        """
            Gọi GPT-4 với streaming và yield từng token về.
        """
        full_response = ""
        response = self.openai_client.chat.completions.create(
            model="gpt-4.1-2025-04-14",
            # model="gpt-4o-mini",
            messages=messages,
            temperature=0,
            top_p=1,
            max_tokens=10000,
            stream=True
        )
        for chunk in response:
            for choice in chunk.choices:
                delta = choice.delta
                content = delta.content
                if content:
                    full_response += content
                    yield content


    def requery(self, question, chat_history):
        system_prompt, requery_prompt = self.load_prompt_requery(question, chat_history)
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": requery_prompt},
        ]
        try:
            response = self.openai_client.chat.completions.create(
                model="gpt-4o-mini",
                messages=messages,
                temperature=0.1,
                top_p=1,
                max_tokens=10000,
                stream=False)

        except AIException as e:
            logging.error(str(e))
            raise ErrorCode.LLM_REWRITE_ERROR
        full_response = response.choices[0].message.content
        return full_response


    @staticmethod
    def load_prompt(context,question):
        sys_prompt = """
        You are a helpful AI assistant. Your task is to read the provided context and answer the user's question using only that information.
        Use all relevant details from the context. Do not use outside knowledge or make assumptions.
        If the answer is not in the context, respond with: "Tôi xin lỗi, tôi không tìm thấy thông tin liên quan trong đoạn văn đã cho."
        """

        # user_prompt = f"""
        # DOCUMENT:
        #     {context}
        #
        #     QUESTION:
        #     {question}
        #
        #     INSTRUCTIONS:
        #     Answer the QUESTION using only the content from the DOCUMENT above.
        #     Use all relevant details to provide a complete and direct answer.
        #     Do not include any introductory or explanatory phrases.
        #     The response should have break line for better presentation.
        #     Answer the most accurate and complete response.
        #     Keep all information exactly as provided without changing anything.
        #     If the DOCUMENT does not contain the necessary information to answer the QUESTION, return: Tôi xin lỗi, tôi không tìm thấy thông tin liên quan trong đoạn văn đã cho.
        #     Respond in Vietnamese with markdown.
        # """
        user_prompt = f"""
        DOCUMENT:
        {context}

        QUESTION:
        {question}

        INSTRUCTIONS:
        - Answer the question **strictly based on the DOCUMENT** above.
        - Use **all relevant details** from the DOCUMENT to provide a complete and accurate answer.
        - Format the answer in **Markdown**, including **tables using `|` and `---`** if applicable.
        - Use **line breaks** for clear presentation.
        - **Do not add introductory or explanatory phrases**.
        - **Do not alter or paraphrase the original content** – keep all information exactly as provided.
        - If the DOCUMENT does not contain the necessary information to answer the question, return:
          **Tôi xin lỗi, tôi không tìm thấy thông tin liên quan trong đoạn văn đã cho.**
        - Respond in **Vietnamese** using Markdown.
        """

        return sys_prompt, user_prompt

    def load_prompt_requery(self,question,chat_history):
        SYSTEM_PROMPT_REQUERY = f"""
        Bạn là một trợ lý AI. Nhiệm vụ của bạn là viết lại câu hỏi cuối cùng sao cho rõ ràng và dễ hiểu hơn, dựa vào lịch sử trò chuyện trước đó.
        """
        REQUERY_PROMPT = f"""
        Dựa vào lịch sử trò chuyện trong thẻ <chat_history>, hãy viết lại câu hỏi nằm trong thẻ <question> sao cho rõ ràng và dễ hiểu hơn.
        - Nếu câu hỏi cuối cùng đã rõ ràng, hãy giữ nguyên không thay đổi.
        - Nếu câu hỏi có chứa đại từ mơ hồ (ví dụ: "nó", "công ty", "họ",...) thì hãy thay thế bằng tên hoặc nội dung cụ thể từ lịch sử.
        - Không được thêm thông tin mới ngoài lịch sử và nội dung câu hỏi.
        - Trả lời chỉ bằng một câu hỏi duy nhất, không kèm giải thích.

        <chat_history>
        {chat_history}
        </chat_history>

        <question>
        {question}
        </question>
        """
        return SYSTEM_PROMPT_REQUERY, REQUERY_PROMPT

    def retrieve_chunk(self, chat_request: ChatRequest, rewrite_questions):
        retrieved_lines_with_distances = []
        list_parent_id = []
        chunk_metadata = []

        def process_question(question):
            embedding = self.bge_m3_embedding.inference([question])
            return normalize_vector(embedding[0])

        # ThreadPool for embedding inference
        with ThreadPoolExecutor(max_workers=6) as executor:
            future_to_question = {executor.submit(process_question, q): q for q in rewrite_questions}

            normalized_embeddings = []
            for future in as_completed(future_to_question):
                normalized_embeddings.append(future.result())

        # Batch Search Milvus (nếu repo hỗ trợ batch, cần kiểm tra)
        result_vector = self.text_vector_repository.search(
            feat=normalized_embeddings,
            expr=f"chatbot_code=='{chat_request.chatbot_code}'",
            partitions=[],
            output_fields=["content", "metadata"],
            limit=5
        )
        for hit in result_vector:
            for res in hit:
                content = res.entity.get("content")
                res_metadata = res.entity.get("metadata")
                file_info = res_metadata.get("path")
                parent_id = res_metadata.get("parent_id")
                _id = res.get("id")
                score = res.distance
                if score > 0.1:
                    if parent_id and parent_id not in list_parent_id and _id not in list_parent_id:
                        list_parent_id.append(parent_id)
                        query_result = self.chunk_mongodb_repository.get_by_id_and_code(parent_id, chat_request.chatbot_code)
                        if query_result:
                            query_result_entity = ChunkEntity(**query_result)
                            content = query_result_entity.content
                    if content not in retrieved_lines_with_distances:
                        retrieved_lines_with_distances.append(content)
                        if file_info not in chunk_metadata:
                            chunk_metadata.append(file_info)
        lst_chunks_vector = "/n".join([line_with_distance for line_with_distance in retrieved_lines_with_distances])
        return lst_chunks_vector, chunk_metadata
