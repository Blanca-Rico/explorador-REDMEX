from hmac import compare_digest

import streamlit as st

st.title("Explorador Curricular de Mecatrónica IPN")

config = st.secrets.get("piloto")
if not config or not config.get("correos") or not config.get("contrasena"):
    st.error("Falta configurar el acceso al Explorador.")
    st.stop()

correos = {correo.strip().lower() for correo in config["correos"]}
contrasena = config["contrasena"]
sesion = st.session_state.get("acceso_explorador")

if sesion and sesion["correo"] in correos and compare_digest(
    sesion["contrasena"].encode(), contrasena.encode()
):
    st.success("¡Hola, mundo! Ya puedes entrar al Explorador.")
    if st.button("Cerrar sesión"):
        del st.session_state["acceso_explorador"]
        st.rerun()
else:
    st.session_state.pop("acceso_explorador", None)

    with st.form("inicio_de_sesion", clear_on_submit=True):
        correo = st.text_input("Correo del IPN")
        clave = st.text_input("Contraseña del Explorador", type="password")
        entrar = st.form_submit_button("Iniciar sesión")

    if entrar:
        correo = correo.strip().lower()
        if correo in correos and compare_digest(clave.encode(), contrasena.encode()):
            st.session_state["acceso_explorador"] = {
                "correo": correo,
                "contrasena": contrasena,
            }
            st.rerun()
        st.error("El correo o la contraseña del Explorador no son válidos.")
