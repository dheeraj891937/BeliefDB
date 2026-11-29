(define (problem cc1)
  (:domain crane-memory)
  (:objects
    c1 - crane
    t1 t2 t3 - table
    a b c - block
  )
  (:init
    (handempty c1)
    (ontable a t1)
    (clear a)
    (ontable b t2)
    (clear b)
    (ontable c t3)
    (clear c)
  )
  (:goal (and
    (on a b)
    (ontable c t1)
  ))
)
