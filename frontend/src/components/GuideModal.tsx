import { Check, Compass, Info, PencilLine, Scale, X } from "lucide-react";

export function GuideModal({ onClose }: { onClose: () => void }) {
  return (
    <div className="fixed inset-0 z-40 bg-[#2E3E58]/30 flex items-center justify-center p-3" onClick={onClose} role="presentation">
      <div role="dialog" aria-modal aria-labelledby="guide-title" onClick={(e) => e.stopPropagation()}
        className="w-[640px] max-w-full max-h-[90vh] bg-surface rounded-xl flex flex-col overflow-hidden">
        <div className="px-5 sm:px-6 pt-5 pb-4 flex items-start justify-between border-b border-line">
          <div>
            <h2 id="guide-title" className="text-[19px] font-extrabold text-ink">Hướng dẫn sử dụng</h2>
            <p className="mt-0.5 text-[13px] text-ink-mute">Đọc trong 1 phút để hỏi đúng và hiểu câu trả lời.</p>
          </div>
          <button type="button" onClick={onClose} aria-label="Đóng" className="w-8 h-8 rounded-lg flex items-center justify-center text-ink-faint"><X className="w-4 h-4" /></button>
        </div>
        <div className="px-5 sm:px-6 py-5 flex flex-col gap-5 text-[13.5px] leading-relaxed text-ink-soft overflow-y-auto">
          <section className="flex gap-3">
            <Compass className="w-5 h-5 text-ink-faint shrink-0 mt-0.5" />
            <div><h3 className="font-bold text-ink">Trợ lý trả lời được gì</h3>
              <p>Pháp luật giao thông <b className="text-ink">đường bộ</b> Việt Nam: quy tắc giao thông, mức phạt và trừ điểm giấy phép lái xe, đăng ký xe, đào tạo – sát hạch lái xe, vận tải đường bộ. Không trả lời câu hỏi ngoài lĩnh vực này.</p></div>
          </section>
          <section className="flex gap-3">
            <PencilLine className="w-5 h-5 text-ink-faint shrink-0 mt-0.5" />
            <div className="flex-1"><h3 className="font-bold text-ink">Cách hỏi để có câu trả lời tốt</h3>
              <p>Nêu rõ <b className="text-ink">loại xe</b> và <b className="text-ink">hành vi</b>. Mỗi lần hỏi một vấn đề.</p>
              <ul className="mt-2 flex flex-col gap-1 text-[13px]">
                <li className="flex items-center gap-2"><Check className="w-4 h-4 text-brand-500 shrink-0" /><span className="text-ink">“Xe máy vượt đèn đỏ bị phạt bao nhiêu?”</span></li>
                <li className="flex items-center gap-2"><X className="w-4 h-4 text-ink-faint shrink-0" /><span className="text-ink-faint line-through decoration-ink-ghost">“Vi phạm giao thông thì sao?”</span></li>
              </ul></div>
          </section>
          <section className="flex gap-3">
            <Scale className="w-5 h-5 text-ink-faint shrink-0 mt-0.5" />
            <div className="flex-1"><h3 className="font-bold text-ink">Đọc câu trả lời</h3>
              <ul className="mt-1 flex flex-col gap-1.5">
                <li className="flex items-center gap-2"><span className="cite shrink-0"><span className="n">1</span>Điều 7</span>Bấm để xem nguyên văn điều khoản được trích.</li>
                <li className="flex items-center gap-2"><span className="num-warn px-1 shrink-0">07 ngày</span>Con số chưa đối chiếu được với nguyên văn — hãy tự kiểm tra.</li>
                <li className="flex items-center gap-2"><span className="w-2.5 h-2.5 rounded-full bg-[#F5B93B] mx-1 shrink-0" />Chế độ hạn chế: kết quả tra cứu có thể thiếu.</li>
              </ul></div>
          </section>
          <section className="flex gap-3 rounded-xl bg-surface-2 border border-line p-3">
            <Info className="w-4 h-4 text-ink-faint shrink-0 mt-0.5" />
            <p className="text-[12.5px]">Thông tin chỉ mang tính tham khảo và không thay thế tư vấn pháp lý. Với vụ việc cụ thể, hãy liên hệ cơ quan có thẩm quyền hoặc luật sư. Câu hỏi của bạn được lưu để cải thiện chất lượng trả lời; với tài khoản, câu hỏi gắn với email của bạn. Dữ liệu được xoá sau khi bảo vệ đồ án, địa chỉ IP chỉ lưu dạng băm.</p>
          </section>
        </div>
        <div className="px-5 sm:px-6 py-4 border-t border-line flex justify-end">
          <button type="button" onClick={onClose} className="h-10 px-5 rounded-xl bg-brand-400 text-white text-[14px] font-semibold">Đã hiểu</button>
        </div>
      </div>
    </div>
  );
}
