(define (problem p12)
  (:domain blocks-complex)
  (:objects
    c1 - crane
    t1 - table
    a b c d - block
  )
  (:init
    (handempty c1)
    (heavy-capable c1)
    (heavy d)
    (on a b)
    (on b c)
    (on c d)
    (ontable d t1)
    (clear a)
  )
  (:goal (and
    (on d c)
    (on c b)
    (on b a)
  ))
)