# ACC Android rev22 review candidate

Existing release.json remains v1.1.6 rev20. Review only: no deployment or rearming of expired grants. Keep historical rev18/19/20/21 sources and pins. The v22 worker admits only an explicitly configured Android request and signed receipt; retains legacy v116 relay scope, exact historical receipt checks and expiry. Real cloud deployment, compatible host marker, fresh scoped one-job key, relay readback and signed roundtrip remain required.

Rev22 admission uses ANDROID_V22_* properties. The rev18 ANDROID_V02_* grant cannot be reused by the new worker. The relay project remains scoped to a fresh one-job ticket.
