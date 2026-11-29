(define (problem p05)
  (:domain blocks-complex)
  (:objects
    c1 - crane
    t1 - table
    a b c - block
  )
  (:init
    (handempty c1)
    (on a b)
    (on b c)
    (ontable c t1)
    (clear a)
    (table-full t1) ;; Table t1 is marked full
  )
  (:goal (and
    (ontable a t1)
  ))
)