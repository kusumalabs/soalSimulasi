import re
import streamlit as st


def parse_questions(raw_text):
    """Parse teks batch soal menjadi struktur data list of dict.

    Format yang didukung per soal:
    #p1:Pertanyaan
    ans1:A. Opsi A@;B. Opsi B;C. Opsi C
    expl1:Pembahasan boleh kosong
    """
    if not raw_text or not raw_text.strip():
        raise ValueError("Input soal masih kosong.")

    question_pattern = re.compile(r"^#p(\d+)\s*:\s*(.*)$")
    answer_pattern = re.compile(r"^ans(\d+)\s*:\s*(.*)$")
    explanation_pattern = re.compile(r"^expl(\d+)\s*:\s*(.*)$")

    questions = {}
    answers = {}
    explanations = {}

    lines = [line.strip() for line in raw_text.splitlines() if line.strip()]

    for line_number, line in enumerate(lines, start=1):
        question_match = question_pattern.match(line)
        answer_match = answer_pattern.match(line)
        explanation_match = explanation_pattern.match(line)

        if question_match:
            number = int(question_match.group(1))
            text = question_match.group(2).strip()
            if not text:
                raise ValueError(f"Format pertanyaan salah pada nomor {number}: pertanyaan tidak boleh kosong.")
            if number in questions:
                raise ValueError(f"Format pertanyaan salah: nomor #p{number} duplikat.")
            questions[number] = text
            continue

        if answer_match:
            number = int(answer_match.group(1))
            text = answer_match.group(2).strip()
            if not text:
                raise ValueError(f"ans{number} tidak boleh kosong.")
            if number in answers:
                raise ValueError(f"Format jawaban salah: ans{number} duplikat.")
            answers[number] = text
            continue

        if explanation_match:
            number = int(explanation_match.group(1))
            text = explanation_match.group(2).strip()
            if number in explanations:
                raise ValueError(f"Format pembahasan salah: expl{number} duplikat.")
            explanations[number] = text
            continue

        if line.startswith("#p"):
            raise ValueError(f"Format pertanyaan salah pada baris {line_number}: gunakan format #pN:pertanyaan.")
        if line.startswith("ans"):
            raise ValueError(f"Format jawaban salah pada baris {line_number}: gunakan format ansN:opsi.")
        if line.startswith("expl"):
            raise ValueError(f"Format pembahasan salah pada baris {line_number}: gunakan format explN:pembahasan.")

        raise ValueError(
            f"Format pertanyaan salah pada baris {line_number}. "
            "Setiap baris harus diawali #pN:, ansN:, atau explN:."
        )

    if not questions:
        raise ValueError("Format pertanyaan salah: tidak ditemukan baris #pN:.")

    question_numbers = set(questions.keys())
    answer_numbers = set(answers.keys())
    explanation_numbers = set(explanations.keys())

    if question_numbers != answer_numbers or question_numbers != explanation_numbers:
        missing_answers = sorted(question_numbers - answer_numbers)
        extra_answers = sorted(answer_numbers - question_numbers)
        missing_explanations = sorted(question_numbers - explanation_numbers)
        extra_explanations = sorted(explanation_numbers - question_numbers)

        details = []
        if missing_answers:
            details.append("ans tidak ditemukan untuk nomor: " + ", ".join(map(str, missing_answers)))
        if extra_answers:
            details.append("ans tanpa pertanyaan untuk nomor: " + ", ".join(map(str, extra_answers)))
        if missing_explanations:
            details.append("expl tidak ditemukan untuk nomor: " + ", ".join(map(str, missing_explanations)))
        if extra_explanations:
            details.append("expl tanpa pertanyaan untuk nomor: " + ", ".join(map(str, extra_explanations)))

        raise ValueError("Nomor #p, ans, dan expl tidak sinkron. " + " | ".join(details))

    parsed_questions = []

    for number in sorted(question_numbers):
        raw_options = [option.strip() for option in answers[number].split(";") if option.strip()]

        if not raw_options:
            raise ValueError(f"ans{number} tidak ditemukan atau tidak memiliki pilihan jawaban.")

        clean_options = []
        correct_indexes = []

        for index, option in enumerate(raw_options):
            is_correct = option.endswith("@")
            clean_option = option[:-1].strip() if is_correct else option.strip()

            if not clean_option:
                raise ValueError(f"Format jawaban salah pada ans{number}: opsi tidak boleh kosong.")

            clean_options.append(clean_option)
            if is_correct:
                correct_indexes.append(index)

        if len(correct_indexes) == 0:
            raise ValueError(f"Jawaban benar pada ans{number} belum diberi tanda @.")

        if len(correct_indexes) > 1:
            raise ValueError(f"Terdapat lebih dari satu jawaban benar pada ans{number}.")

        parsed_questions.append(
            {
                "number": number,
                "question": questions[number],
                "options": clean_options,
                "correct_index": correct_indexes[0],
                "explanation": explanations[number],
            }
        )

    return parsed_questions


def calculate_score():
    """Hitung nilai berdasarkan jawaban user yang tersimpan di st.session_state."""
    questions = st.session_state.get("questions", [])
    total_questions = len(questions)

    if total_questions == 0:
        return {
            "score": 0,
            "total_questions": 0,
            "correct_count": 0,
            "wrong_count": 0,
            "correct_percentage": 0,
        }

    correct_count = 0

    for index, question in enumerate(questions):
        answer_key = f"answer_{index}"
        user_answer_index = st.session_state.get(answer_key)

        if user_answer_index == question["correct_index"]:
            correct_count += 1

    wrong_count = total_questions - correct_count
    score = (correct_count / total_questions) * 100
    correct_percentage = score

    return {
        "score": score,
        "total_questions": total_questions,
        "correct_count": correct_count,
        "wrong_count": wrong_count,
        "correct_percentage": correct_percentage,
    }


def render_input_page():
    """Render halaman input soal batch."""
    st.header("Input Soal")
    st.write("Masukkan soal secara batch menggunakan format yang sudah ditentukan.")

    sample_text = """#p1:Apa yang dimaksud dengan hewan herbivora?
ans1:A. Hewan Pemakan Daun/Rumput@;B. Hewan Pemakan Daging;C. Hewan pemakan segala;D. Jawaban salah semua
expl1:Jawaban A karena herbivora adalah hewan pemakan tumbuhan.
#p2:Apa yang dimaksud dengan hewan omnivora?
ans2:A. Hewan Pemakan Daun/Rumput;B. Hewan Pemakan Daging;C. Hewan pemakan segala@;D. Jawaban salah semua
expl2:Jawaban C karena omnivora adalah hewan pemakan tumbuhan dan daging."""

    raw_text = st.text_area(
        "Input soal batch",
        value=st.session_state.get("raw_questions", ""),
        height=320,
        placeholder=sample_text,
    )

    with st.expander("Contoh format input"):
        st.code(sample_text, language="text")

    if st.button("Simpan Soal Sementara", type="primary"):
        if not raw_text.strip():
            st.warning("Input soal masih kosong. Silakan isi soal terlebih dahulu.")
            return

        try:
            parsed_questions = parse_questions(raw_text)
            st.session_state["raw_questions"] = raw_text
            st.session_state["questions"] = parsed_questions
            st.session_state["quiz_submitted"] = False

            for index in range(len(parsed_questions)):
                st.session_state.pop(f"answer_{index}", None)

            st.success(f"Berhasil menyimpan {len(parsed_questions)} soal sementara.")
            st.info("Silakan buka halaman Kerjakan Soal untuk mulai mengerjakan.")

        except ValueError as error:
            st.error(str(error))


def render_quiz_page():
    """Render halaman pengerjaan soal dan hasil penilaian."""
    st.header("Kerjakan Soal")

    questions = st.session_state.get("questions", [])

    if not questions:
        st.info("Belum ada soal tersimpan. Silakan input soal terlebih dahulu pada halaman Input Soal.")
        return

    st.write(f"Jumlah soal tersedia: **{len(questions)}**")

    for index, question in enumerate(questions):
        st.subheader(f"Soal {index + 1}")
        st.write(question["question"])

        answer_key = f"answer_{index}"
        option_indexes = list(range(len(question["options"])))

        st.radio(
            "Pilih jawaban:",
            options=option_indexes,
            format_func=lambda option_index, opts=question["options"]: opts[option_index],
            key=answer_key,
            index=None,
        )

    if st.button("Hitung Nilai", type="primary"):
        st.session_state["quiz_submitted"] = True

    if st.session_state.get("quiz_submitted", False):
        result = calculate_score()

        st.divider()
        st.header("Ringkasan Nilai")
        col1, col2, col3, col4, col5 = st.columns(5)
        col1.metric("Nilai Akhir", f"{result['score']:.2f}")
        col2.metric("Jumlah Soal", result["total_questions"])
        col3.metric("Jumlah Benar", result["correct_count"])
        col4.metric("Jumlah Salah", result["wrong_count"])
        col5.metric("Persentase Benar", f"{result['correct_percentage']:.2f}%")

        st.divider()
        st.header("Kunci Jawaban dan Pembahasan")

        for index, question in enumerate(questions):
            answer_key = f"answer_{index}"
            user_answer_index = st.session_state.get(answer_key)
            correct_index = question["correct_index"]

            user_answer = (
                question["options"][user_answer_index]
                if user_answer_index is not None
                else "Belum dijawab"
            )
            correct_answer = question["options"][correct_index]
            is_correct = user_answer_index == correct_index
            status = "✅ Benar" if is_correct else "❌ Salah"
            explanation = question["explanation"] if question["explanation"] else "Tidak ada pembahasan."

            st.subheader(f"Soal {index + 1}: {status}")
            st.write(f"**Pertanyaan:** {question['question']}")
            st.write(f"**Jawaban user:** {user_answer}")
            st.write(f"**Jawaban benar:** {correct_answer}")

            st.write("**Daftar jawaban:**")
            for option_index, option in enumerate(question["options"]):
                if option_index == correct_index:
                    st.markdown(
                        f"<div style='background-color:#d4edda;color:#155724;"
                        f"padding:8px;border-radius:6px;margin-bottom:6px;'>"
                        f"<strong>{option}</strong> — Jawaban benar</div>",
                        unsafe_allow_html=True,
                    )
                elif user_answer_index is not None and option_index == user_answer_index and not is_correct:
                    st.markdown(
                        f"<div style='background-color:#f8d7da;color:#721c24;"
                        f"padding:8px;border-radius:6px;margin-bottom:6px;'>"
                        f"<strong>{option}</strong> — Jawaban user</div>",
                        unsafe_allow_html=True,
                    )
                else:
                    st.markdown(
                        f"<div style='padding:8px;border-radius:6px;margin-bottom:6px;"
                        f"border:1px solid #e6e6e6;'>{option}</div>",
                        unsafe_allow_html=True,
                    )

            st.write(f"**Pembahasan:** {explanation}")
            st.divider()


def main():
    """Entry point aplikasi Streamlit."""
    st.set_page_config(page_title="Aplikasi Pengerjaan Soal Online", page_icon="📝", layout="wide")

    if "questions" not in st.session_state:
        st.session_state["questions"] = []
    if "quiz_submitted" not in st.session_state:
        st.session_state["quiz_submitted"] = False

    st.title("Aplikasi Pengerjaan Soal Online")

    page = st.sidebar.radio(
        "Navigasi",
        options=["Input Soal", "Kerjakan Soal"],
    )

    if page == "Input Soal":
        render_input_page()
    elif page == "Kerjakan Soal":
        render_quiz_page()


if __name__ == "__main__":
    main()
