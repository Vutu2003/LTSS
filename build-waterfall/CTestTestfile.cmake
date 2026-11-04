# CMake generated Testfile for 
# Source directory: /home/vutu/Desktop/LTSS/LTSS2
# Build directory: /home/vutu/Desktop/LTSS/LTSS2/build-waterfall
# 
# This file includes the relevant testing commands required for 
# testing this directory and lists subdirectories to be tested as well.
add_test(aes_correctness "/home/vutu/Desktop/LTSS/LTSS2/build-waterfall/aes_tests")
set_tests_properties(aes_correctness PROPERTIES  _BACKTRACE_TRIPLES "/home/vutu/Desktop/LTSS/LTSS2/CMakeLists.txt;114;add_test;/home/vutu/Desktop/LTSS/LTSS2/CMakeLists.txt;0;")
add_test(aes_openmp_correctness "/home/vutu/Desktop/LTSS/LTSS2/build-waterfall/aes_openmp_tests")
set_tests_properties(aes_openmp_correctness PROPERTIES  _BACKTRACE_TRIPLES "/home/vutu/Desktop/LTSS/LTSS2/CMakeLists.txt;121;add_test;/home/vutu/Desktop/LTSS/LTSS2/CMakeLists.txt;0;")
add_test(rgb_image_correctness "/home/vutu/Desktop/LTSS/LTSS2/build-waterfall/rgb_image_tests")
set_tests_properties(rgb_image_correctness PROPERTIES  _BACKTRACE_TRIPLES "/home/vutu/Desktop/LTSS/LTSS2/CMakeLists.txt;128;add_test;/home/vutu/Desktop/LTSS/LTSS2/CMakeLists.txt;0;")
