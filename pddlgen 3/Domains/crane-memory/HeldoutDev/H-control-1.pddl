(define (problem dc1)
  (:domain crane-memory)
  (:objects
    c1 c2 - crane
    t1 t2 - table
    a b c d - block
  )
  (:init
    (handempty c1)
    (handempty c2)
    (ontable a t1)
    (ontable b t1)
    (clear a)
    (clear b)
    (ontable c t2)
    (ontable d t2)
    (clear c)
    (clear d)
  )
  (:goal (and
    (on a b)
    (on c d)
    (on b c)
  ))
)
