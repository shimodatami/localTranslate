fn main() {
    println!("cargo:rerun-if-changed=../src/mark.ico");
    winresource::WindowsResource::new()
        .set_icon("../src/mark.ico")
        .set("CompanyName", "shimodatami")
        .set("FileDescription", "localTranslate · GPUI")
        .compile()
        .unwrap();
}
