from hmac import compare_digest

import streamlit as st


st.set_page_config(
    page_title="Explorador Curricular de Mecatrónica IPN",
    layout="wide",
)


def mostrar_inicio_de_sesion():
    usuarios = st.secrets.get("usuarios_explorador", {})

    if not usuarios:
        st.error("Agrega la sección [usuarios_explorador] en Secrets de Streamlit.")
        return

    with st.form("inicio_de_sesion", clear_on_submit=True):
        correo = st.text_input("Correo", placeholder="tu_correo@ipn.mx")
        contrasena = st.text_input("Contraseña", type="password")
        entrar = st.form_submit_button("Entrar")

    if not entrar:
        return

    correo = correo.strip().lower()
    usuarios_por_correo = {
        correo_registrado.strip().lower(): clave
        for correo_registrado, clave in usuarios.items()
    }
    clave_registrada = usuarios_por_correo.get(correo)

    if isinstance(clave_registrada, str) and compare_digest(
        contrasena.encode("utf-8"),
        clave_registrada.encode("utf-8"),
    ):
        st.session_state["correo_explorador"] = correo
        st.rerun()

    st.error("El correo o la contraseña son incorrectos.")


def main():
    st.title("Explorador Curricular de Mecatrónica")
    st.caption("Rediseño Curricular de Ingeniería Mecatrónica del IPN")

    correo = st.session_state.get("correo_explorador")
    if not correo:
        mostrar_inicio_de_sesion()
        return

    with st.sidebar:
        st.write(correo)
        if st.button("Cerrar sesión"):
            st.session_state.clear()
            st.rerun()

    from explorador_curricular import mostrar_explorador_curricular

    mostrar_explorador_curricular()


if __name__ == "__main__":
    main()
