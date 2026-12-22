---
title: Tổng của số chẵn và số lẻ
source: content/Z0-even-and-odd/01-parity/02-sums.md
source_hash: d5a3e67f
translator: the tests of chb
reviewed_by: ""
---

Cộng $3$ với $5$. Mỗi số lẻ mang theo một đồng xu lẻ, và hai đồng xu lẻ tạo thành một cặp mới, nên $3 + 5 = 8$ là số chẵn. Euclid đã đưa ra các quy tắc này khoảng năm 300 trước Công nguyên [@euclid, Book IX]. Bảng sau cho thấy cả bốn trường hợp.

| $m$ | $n$ | $m + n$ |
| --- | --- | --- |
| chẵn | chẵn | chẵn |
| chẵn | lẻ | lẻ |
| lẻ | chẵn | lẻ |
| lẻ | lẻ | chẵn |

::: theorem thm:odd-add-odd (Lẻ cộng lẻ)
Tổng của hai [[odd-number|số lẻ]] là một [[even-number]].
:::

::: proof
Viết $m = 2j + 1$ và $n = 2k + 1$. Khi đó

$$
m + n = 2j + 2k + 2 = 2(j + k + 1),
$$ {#eq:odd-add-odd}

và số này là chẵn theo @def:even.
:::

::: lean thm:odd-add-odd
:::

::: lemma lem:even-add (Chẵn cộng chẵn) {lean="none: Mathlib có nó với tên Even.add"}
Tổng của hai số chẵn là số chẵn.
:::

::: proof
Nếu $m = 2j$ và $n = 2k$ thì $m + n = 2(j + k)$.
:::

::: corollary cor:odd-count (Đếm các số hạng lẻ) {lean="none: thư viện mẫu chỉ gắn với hai định lý"}
Một tổng các số nguyên là lẻ khi và chỉ khi số các số hạng lẻ của nó là số lẻ.
:::

::: proof
Xếp các số hạng lẻ thành từng cặp. Mỗi cặp có tổng chẵn theo @eq:odd-add-odd, và các số hạng chẵn cộng lại được một số chẵn theo @lem:even-add. Còn thừa một số hạng lẻ khi và chỉ khi số các số hạng lẻ là số lẻ, và số hạng thừa đó làm cả tổng thành số lẻ.
:::

::: example ex:one-to-five
Tổng $1 + 2 + 3 + 4 + 5$ có ba số hạng lẻ là $1$, $3$ và $5$. Ba là số lẻ, nên tổng là số lẻ, và đúng là tổng bằng $15$.
:::

::: remark rem:products
Tích theo một quy tắc khác. Tích của các số nguyên là chẵn khi có một thừa số chẵn, và chỉ là lẻ khi mọi thừa số đều lẻ.
:::

::: informal
Một số lẻ là nhiều cặp cùng với một đồng xu lẻ. Đặt hai đồng xu lẻ cạnh nhau thì chúng thành một cặp.
:::

### Tính chẵn lẻ trong một trò chơi {#sec:parity-game}

Hai người bạn lần lượt lấy một hoặc hai đồng xu từ một đống có $10$ [đồng xu]{.idx sub="trong trò chơi"}. Mỗi lượt làm đống xu giảm đi một số lẻ hoặc một số chẵn. Nhờ @cor:odd-count, bạn theo dõi được tính chẵn lẻ của đống xu sau mỗi lượt mà không cần đếm số xu còn lại.

::: note {for=teachers}
Hãy cho cả nhóm chơi theo từng đôi trước, rồi ghi lại tính chẵn lẻ của đống xu sau mỗi lượt.
:::
