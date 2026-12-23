import { useEffect, useState } from "react";

/** The value, but only after it has stopped changing for `ms`. Keeps search from sending a request per key press. */
export function useDebounced<T>(value: T, ms = 350): T {
  const [v, setV] = useState(value);
  useEffect(() => {
    const id = setTimeout(() => setV(value), ms);
    return () => clearTimeout(id);
  }, [value, ms]);
  return v;
}
