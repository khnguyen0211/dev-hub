// The name next to the Baton mark (mockup 010, T2): "Dev" sits a little high in the dev colour and "Hub" a little low in the test
// colour, like the two legs of the mark. Syne ExtraBold; the rules are in styles/app.css (`.wordmark`). One word to a screen reader.
import { PRODUCT_NAME } from "../../lib/product-name";

export function Wordmark() {
  return (
    <b className="wordmark">
      <span className="wm-sr">{PRODUCT_NAME}</span>
      <span className="wm-dev" aria-hidden="true">Dev</span><span className="wm-hub" aria-hidden="true">Hub</span>
    </b>
  );
}
